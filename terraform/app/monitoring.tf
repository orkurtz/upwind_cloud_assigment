resource "aws_cloudwatch_dashboard" "main" {
  dashboard_name = "phishing"

  dashboard_body = jsonencode({
    widgets = [
      {
        type   = "alarm"
        width  = 24
        height = 2
        properties = {
          title  = "System status"
          alarms = [aws_cloudwatch_metric_alarm.servers.arn]
        }
      },
      {
        type   = "metric"
        width  = 12
        height = 6
        properties = {
          title  = "CPU of the servers (%)"
          region = "eu-north-1"
          stat   = "Average"
          period = 300
          metrics = [
            ["AWS/EC2", "CPUUtilization", "InstanceId", aws_instance.web_a.id],
            ["AWS/EC2", "CPUUtilization", "InstanceId", aws_instance.web_b.id]
          ]
        }
      },
      {
        type   = "metric"
        width  = 12
        height = 6
        properties = {
          title  = "Requests, success and errors"
          region = "eu-north-1"
          stat   = "Sum"
          period = 60
          metrics = [
            ["AWS/ApplicationELB", "RequestCount", "LoadBalancer", aws_lb.main.arn_suffix],
            ["AWS/ApplicationELB", "HTTPCode_Target_2XX_Count", "LoadBalancer", aws_lb.main.arn_suffix],
            ["AWS/ApplicationELB", "HTTPCode_Target_3XX_Count", "LoadBalancer", aws_lb.main.arn_suffix],
            ["AWS/ApplicationELB", "HTTPCode_Target_4XX_Count", "LoadBalancer", aws_lb.main.arn_suffix],
            ["AWS/ApplicationELB", "HTTPCode_Target_5XX_Count", "LoadBalancer", aws_lb.main.arn_suffix],
            ["AWS/ApplicationELB", "HTTPCode_ELB_5XX_Count", "LoadBalancer", aws_lb.main.arn_suffix]
          ]
        }
      },
      {
        type   = "metric"
        width  = 12
        height = 6
        properties = {
          title  = "Healthy servers"
          region = "eu-north-1"
          stat   = "Minimum"
          period = 60
          metrics = [
            ["AWS/ApplicationELB", "HealthyHostCount", "TargetGroup", aws_lb_target_group.web.arn_suffix, "LoadBalancer", aws_lb.main.arn_suffix]
          ]
        }
      },
      {
        type   = "metric"
        width  = 12
        height = 6
        properties = {
          title  = "Response time (seconds)"
          region = "eu-north-1"
          stat   = "Average"
          period = 60
          metrics = [
            ["AWS/ApplicationELB", "TargetResponseTime", "LoadBalancer", aws_lb.main.arn_suffix]
          ]
        }
      },
      {
        type   = "log"
        width  = 24
        height = 8
        properties = {
          title  = "Latest scans"
          region = "eu-north-1"
          view   = "table"
          query  = "SOURCE '/phishing/app' | fields @timestamp, @logStream, @message | filter @message like /scan saved/ | sort @timestamp desc | limit 20"
        }
      }
    ]
  })
}

resource "aws_cloudwatch_log_group" "app" {
  name              = "/phishing/app"
  retention_in_days = 7
}

# alarm when fewer than 2 servers are healthy
resource "aws_cloudwatch_metric_alarm" "servers" {
  alarm_name          = "phishing-servers"
  namespace           = "AWS/ApplicationELB"
  metric_name         = "HealthyHostCount"
  statistic           = "Minimum"
  period              = 60
  evaluation_periods  = 1
  comparison_operator = "LessThanThreshold"
  threshold           = 2
  treat_missing_data  = "breaching"

  dimensions = {
    TargetGroup  = aws_lb_target_group.web.arn_suffix
    LoadBalancer = aws_lb.main.arn_suffix
  }
}
