# Amazon Linux 2023 image
data "aws_ami" "amazon_linux" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["al2023-ami-2023.*-x86_64"]
  }
}

resource "aws_instance" "web_a" {
  ami                         = data.aws_ami.amazon_linux.id
  instance_type               = "t3.micro"
  subnet_id                   = data.terraform_remote_state.base.outputs.public_subnet_ids[0]
  vpc_security_group_ids      = [data.terraform_remote_state.base.outputs.ec2_sg_id]
  iam_instance_profile        = aws_iam_instance_profile.ec2.name
  associate_public_ip_address = true

  # install and start the app on first boot
  user_data = templatefile("user_data.sh", {
    db_address    = data.terraform_remote_state.base.outputs.db_address
    db_secret_arn = data.terraform_remote_state.base.outputs.db_secret_arn
  })
  user_data_replace_on_change = true

  tags = { Name = "phishing-web-a" }
}

resource "aws_instance" "web_b" {
  ami                         = data.aws_ami.amazon_linux.id
  instance_type               = "t3.micro"
  subnet_id                   = data.terraform_remote_state.base.outputs.public_subnet_ids[1]
  vpc_security_group_ids      = [data.terraform_remote_state.base.outputs.ec2_sg_id]
  iam_instance_profile        = aws_iam_instance_profile.ec2.name
  associate_public_ip_address = true

  # install and start the app on first boot
  user_data = templatefile("user_data.sh", {
    db_address    = data.terraform_remote_state.base.outputs.db_address
    db_secret_arn = data.terraform_remote_state.base.outputs.db_secret_arn
  })
  user_data_replace_on_change = true

  tags = { Name = "phishing-web-b" }
}