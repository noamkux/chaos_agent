// Runs every journey at a constant arrival rate, so a slow or stuck system cannot slow the
// measurement down. The config comes from the JSON file in CONFIG_FILE, written by measure_journeys.
// A step sends a form or a JSON body. In a path, a form value or a JSON text, {uuid} is a new random id every
// time, for applications that refuse a request id they have seen (an idempotency key), and {user} is one
// random id for the whole visit, for applications where the browser says who it is.
import http from 'k6/http';
import exec from 'k6/execution';
import { Counter, Trend } from 'k6/metrics';

const config = JSON.parse(open(__ENV.CONFIG_FILE));

const journeyOk = new Counter('journey_ok');
const journeyFailed = new Counter('journey_failed');
const journeyDuration = new Trend('journey_duration', true);

export const options = {
    discardResponseBodies: true,
    scenarios: Object.fromEntries(Object.keys(config.journeys).map((name) => [name, {
        executor: 'constant-arrival-rate',
        rate: config.new_users_per_second,
        timeUnit: '1s',
        duration: `${config.measure_for_s}s`,
        // All of them up front: starting users mid-run would happen just when the system gets stuck.
        preAllocatedVUs: config.concurrent_users[name],
        maxVUs: config.concurrent_users[name],
        gracefulStop: `${config.fail_request_after_s}s`,
        exec: 'run',
        env: { JOURNEY: name },
    }])),
};

// A random id in the form of a UUID (version 4), enough to be new for every user of a measurement.
function randomId() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
        const r = Math.floor(Math.random() * 16);
        return (c === 'x' ? r : (r % 4) + 8).toString(16);
    });
}

// A value of the config with its ids filled in, whatever its shape.
function fill(value, user) {
    if (typeof value === 'string') {
        return value.replace(/{uuid}/g, randomId).replace(/{user}/g, user);
    }
    if (Array.isArray(value)) {
        return value.map((item) => fill(item, user));
    }
    if (value !== null && typeof value === 'object') {
        return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, fill(item, user)]));
    }
    return value;
}

export function run() {
    const name = __ENV.JOURNEY;
    const started = Date.now();
    // The second in which this user arrived, counted from the start of the measurement.
    const second = String(Math.floor((started - exec.scenario.startTime) / 1000));
    const jar = new http.CookieJar();
    const user = randomId();
    let error = null;
    for (const step of config.journeys[name]) {
        const expect = step.expect || {};
        const params = { jar, timeout: `${config.fail_request_after_s}s`, tags: { journey: name } };
        // Bodies are discarded to save memory; kept only for a step that looks for a text in one.
        if (expect.body_contains || expect.body_excludes) {
            params.responseType = 'text';
        }
        let body = step.form ? fill(step.form, user) : null;
        if (step.json) {
            body = JSON.stringify(fill(step.json, user));
            params.headers = { 'Content-Type': 'application/json' };
        }
        const res = http.request(step.method, config.base_url + fill(step.path, user), body, params);
        if (res.status === 0) {
            error = res.error_code === 1050 ? 'timeout' : `network error ${res.error_code}`;
            break;
        }
        if (res.status >= 400) {
            error = `http ${res.status}`;
            break;
        }
        // An application that reports a failure in a page that loads (a redirect to /login?msg=Login Failed)
        // says what a success looks like in target.yaml. The final URL is decoded, so a message in it reads
        // as written whether its spaces were sent as + or %20.
        let url = String(res.url).replace(/\+/g, ' ');
        try {
            url = decodeURIComponent(url);
        } catch (e) {
            // A malformed escape: compare with the URL as it came.
        }
        if ((expect.url_contains && !url.includes(expect.url_contains))
            || (expect.body_contains && !String(res.body || '').includes(expect.body_contains))
            || (expect.body_excludes && String(res.body || '').includes(expect.body_excludes))) {
            error = 'unexpected response';
            break;
        }
    }
    const tags = { journey: name, second };
    journeyDuration.add(Date.now() - started, tags);
    if (error === null) {
        journeyOk.add(1, tags);
    } else {
        journeyFailed.add(1, { ...tags, error });
    }
}