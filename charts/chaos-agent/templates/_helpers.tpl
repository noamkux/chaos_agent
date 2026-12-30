{{- define "chaos-agent.postgresql.fullname" -}}
{{- printf "%s-postgresql" .Release.Name -}}
{{- end -}}

{{- define "chaos-agent.postgresql.selectorLabels" -}}
app.kubernetes.io/name: postgresql
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{- define "chaos-agent.postgresql.secretName" -}}
{{- if .Values.postgresql.auth.existingSecret -}}
{{- .Values.postgresql.auth.existingSecret -}}
{{- else -}}
{{- include "chaos-agent.postgresql.fullname" . -}}
{{- end -}}
{{- end -}}

{{- /* The tool servers. Called with (list $ $role), where $role is cluster-api or load-runner. */ -}}
{{- define "chaos-agent.servers.fullname" -}}
{{- printf "%s-%s" (index . 0).Release.Name (index . 1) -}}
{{- end -}}

{{- define "chaos-agent.servers.selectorLabels" -}}
app.kubernetes.io/name: servers
app.kubernetes.io/instance: {{ (index . 0).Release.Name }}
app.kubernetes.io/component: {{ index . 1 }}
{{- end -}}

{{- define "chaos-agent.servers.tokenSecret" -}}
{{- .Values.servers.auth.existingSecret | default (printf "%s-servers-token" .Release.Name) -}}
{{- end -}}

{{- /* CEL: the pod spec at path (string) did not change in any field that would run other code or gain
privileges, compared to the same path in oldObject. Called with (list "object.spec" "oldObject.spec"). */ -}}
{{- define "chaos-agent.servers.podGuard" -}}
{{- $new := index . 0 -}}{{- $old := index . 1 -}}
{{ $new }}.containers.map(c, c.image) == {{ $old }}.containers.map(c, c.image)
&& {{ $new }}.containers.map(c, c.?command.orValue([])) == {{ $old }}.containers.map(c, c.?command.orValue([]))
&& {{ $new }}.containers.map(c, c.?args.orValue([])) == {{ $old }}.containers.map(c, c.?args.orValue([]))
&& {{ $new }}.containers.map(c, c.?securityContext.orValue({})) == {{ $old }}.containers.map(c, c.?securityContext.orValue({}))
&& {{ $new }}.?initContainers.orValue([]) == {{ $old }}.?initContainers.orValue([])
&& {{ $new }}.?serviceAccountName.orValue("") == {{ $old }}.?serviceAccountName.orValue("")
&& {{ $new }}.?automountServiceAccountToken.orValue(true) == {{ $old }}.?automountServiceAccountToken.orValue(true)
&& {{ $new }}.?hostNetwork.orValue(false) == {{ $old }}.?hostNetwork.orValue(false)
&& {{ $new }}.?hostPID.orValue(false) == {{ $old }}.?hostPID.orValue(false)
&& {{ $new }}.?hostIPC.orValue(false) == {{ $old }}.?hostIPC.orValue(false)
&& {{ $new }}.?securityContext.orValue({}) == {{ $old }}.?securityContext.orValue({})
&& {{ $new }}.?volumes.orValue([]) == {{ $old }}.?volumes.orValue([])
{{- end -}}
