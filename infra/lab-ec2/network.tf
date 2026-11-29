# The lab's own network: one public subnet with a route to the internet. No NAT, no private
# subnets: the instance needs a public address for SSH and for pulling images, and the security
# group is what keeps everything else out.

resource "aws_vpc" "lab" {
  cidr_block = "10.42.0.0/16"
  tags       = { Name = "chaos-lab" }
}

resource "aws_internet_gateway" "lab" {
  vpc_id = aws_vpc.lab.id
  tags   = { Name = "chaos-lab" }
}

# Not every zone offers every instance type: the subnet goes in a zone that has this one.
data "aws_ec2_instance_type_offerings" "lab" {
  location_type = "availability-zone"
  filter {
    name   = "instance-type"
    values = [var.instance_type]
  }
}

resource "aws_subnet" "lab" {
  vpc_id            = aws_vpc.lab.id
  cidr_block        = "10.42.1.0/24"
  availability_zone = sort(data.aws_ec2_instance_type_offerings.lab.locations)[0]
  tags              = { Name = "chaos-lab" }
}

resource "aws_route_table" "lab" {
  vpc_id = aws_vpc.lab.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.lab.id
  }

  tags = { Name = "chaos-lab" }
}

resource "aws_route_table_association" "lab" {
  subnet_id      = aws_subnet.lab.id
  route_table_id = aws_route_table.lab.id
}
