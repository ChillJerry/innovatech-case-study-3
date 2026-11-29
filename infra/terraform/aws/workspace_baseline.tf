
resource "aws_ssm_association" "workspace_security_baseline" {
  name                = "AWS-RunPowerShellScript"
  association_name    = "innovatech-cs3-workspace-security-baseline"
  schedule_expression = "rate(1 day)"
  compliance_severity = "HIGH"
  max_concurrency     = "1"
  max_errors          = "0"

  targets {
    key    = "tag:ManagedBy"
    values = ["hr-automation"]
  }

  parameters = {
    commands = <<-PS
      $ErrorActionPreference = 'Stop'

      Set-NetFirewallProfile -Profile Domain,Private,Public -Enabled True -DefaultInboundAction Block
      Set-MpPreference -DisableRealtimeMonitoring $false

      $defender = Get-MpComputerStatus

      if (-not $defender.AntivirusEnabled -or -not $defender.RealTimeProtectionEnabled) {
          throw "Microsoft Defender protection is not enabled"
      }

      foreach ($profile in (Get-NetFirewallProfile -PolicyStore ActiveStore)) {
          if ([string]$profile.Enabled -ne "True") {
              throw "Windows Firewall disabled for $($profile.Name)"
          }

          if ([string]$profile.DefaultInboundAction -ne "Block") {
              throw "Inbound firewall policy is not restrictive for $($profile.Name)"
          }
      }

      Write-Output "WINDOWS_BASELINE=COMPLIANT"
    PS
  }

  tags = {
    Project   = "case-study-3"
    ManagedBy = "terraform"
  }
}
