resource "aws_lb" "main" {
  name               = "phishing-alb"
  load_balancer_type = "application"
  subnets            = data.terraform_remote_state.base.outputs.public_subnet_ids
  security_groups    = [data.terraform_remote_state.base.outputs.alb_sg_id]
}

# the list of servers
resource "aws_lb_target_group" "web" {
  name     = "phishing-web"
  port     = 8080
  protocol = "HTTP"
  vpc_id   = data.terraform_remote_state.base.outputs.vpc_id

  health_check {
    path                = "/health"
    interval            = 10
    healthy_threshold   = 2
    unhealthy_threshold = 2
  }
}

resource "aws_lb_target_group_attachment" "web_a" {
  target_group_arn = aws_lb_target_group.web.arn
  target_id        = aws_instance.web_a.id
}

resource "aws_lb_target_group_attachment" "web_b" {
  target_group_arn = aws_lb_target_group.web.arn
  target_id        = aws_instance.web_b.id
}

# port 80 -> the list of servers
resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.web.arn
  }
}

output "site_url" {
  value = "http://${aws_lb.main.dns_name}"
}