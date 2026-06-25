import os
from typing import Optional
from datetime import datetime

from app.core.logging import logger


class EmailService:
    """Service for sending transactional emails via SendGrid."""

    def __init__(self):
        self._client = None
        api_key = os.getenv("SENDGRID_API_KEY")
        if api_key:
            try:
                from sendgrid import SendGridAPIClient
                self._client = SendGridAPIClient(api_key)
                self._from_email = os.getenv("FROM_EMAIL", "noreply@aria.redrob.ai")
                logger.info("email_service_initialized", provider="sendgrid")
            except ImportError:
                logger.warning("email_service_unavailable", reason="sendgrid package not installed")
        else:
            logger.warning("email_service_unavailable", reason="SENDGRID_API_KEY not set")

    async def send_email(self, to: str, subject: str, html_body: str) -> dict:
        """Send an email. Never raises — returns success/error dict."""
        if not self._client:
            logger.warning("email_skipped", to=to, subject=subject, reason="no_client")
            return {"success": False, "reason": "no_client"}

        try:
            from sendgrid.helpers.mail import Mail
            message = Mail(
                from_email=self._from_email,
                to_emails=to,
                subject=subject,
                html_content=html_body,
            )
            response = self._client.send(message)
            logger.info("email_sent", to=to, subject=subject, status_code=response.status_code)
            return {"success": True, "status_code": response.status_code}
        except Exception as e:
            logger.error("email_send_failed", to=to, subject=subject, error=str(e))
            return {"success": False, "error": str(e)}

    async def send_outreach_message(
        self,
        candidate_email: str,
        subject: str,
        body: str,
        recruiter_name: str,
    ) -> dict:
        """Send a branded outreach email to a candidate."""
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f9fafb; margin: 0; padding: 0; }}
    .container {{ max-width: 600px; margin: 40px auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
    .header {{ background: linear-gradient(135deg, #7C3AED, #6D28D9); padding: 32px; text-align: center; }}
    .header h1 {{ color: white; margin: 0; font-size: 22px; font-weight: 700; }}
    .header p {{ color: rgba(255,255,255,0.8); margin: 4px 0 0; font-size: 13px; }}
    .body {{ padding: 32px; color: #1f2937; line-height: 1.6; }}
    .body p {{ margin: 0 0 16px; }}
    .footer {{ background: #f3f4f6; padding: 20px 32px; text-align: center; color: #9ca3af; font-size: 12px; }}
    .badge {{ display: inline-block; background: #EDE9FE; color: #7C3AED; padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: 600; margin-bottom: 16px; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>ARIA Recruitment Intelligence</h1>
      <p>Powered by Redrob</p>
    </div>
    <div class="body">
      <div class="badge">Personalized for You</div>
      {body.replace(chr(10), '<br>')}
    </div>
    <div class="footer">
      <p>This message was sent by {recruiter_name} via ARIA Recruitment Platform.</p>
      <p>If you'd prefer not to receive these messages, you can unsubscribe at any time.</p>
    </div>
  </div>
</body>
</html>
"""
        return await self.send_email(candidate_email, subject, html_body)

    async def send_password_reset(self, to: str, reset_link: str) -> dict:
        """Send a password reset email with a purple action button."""
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f9fafb; margin: 0; padding: 0; }}
    .container {{ max-width: 500px; margin: 40px auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
    .header {{ background: linear-gradient(135deg, #7C3AED, #6D28D9); padding: 28px; text-align: center; }}
    .header h1 {{ color: white; margin: 0; font-size: 20px; font-weight: 700; }}
    .body {{ padding: 32px; color: #1f2937; line-height: 1.6; text-align: center; }}
    .body p {{ margin: 0 0 20px; color: #4b5563; }}
    .btn {{ display: inline-block; background: #7C3AED; color: white; text-decoration: none; padding: 14px 32px; border-radius: 8px; font-weight: 600; font-size: 16px; margin: 8px 0 20px; }}
    .link-text {{ font-size: 12px; color: #9ca3af; word-break: break-all; }}
    .footer {{ background: #f3f4f6; padding: 16px; text-align: center; color: #9ca3af; font-size: 12px; }}
    .warning {{ background: #FEF3C7; border: 1px solid #FCD34D; border-radius: 8px; padding: 12px 16px; font-size: 13px; color: #92400E; margin: 16px 0; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Reset Your Password</h1>
    </div>
    <div class="body">
      <p>You requested a password reset for your ARIA account. Click the button below to set a new password.</p>
      <a href="{reset_link}" class="btn">Reset Password</a>
      <div class="warning">This link expires in 1 hour and can only be used once.</div>
      <p class="link-text">If the button doesn't work, paste this link into your browser:<br>{reset_link}</p>
      <p>If you didn't request this, you can safely ignore this email.</p>
    </div>
    <div class="footer">ARIA Recruitment Intelligence — Powered by Redrob</div>
  </div>
</body>
</html>
"""
        return await self.send_email(to, "Reset your ARIA password", html_body)

    async def send_daily_digest(
        self,
        to: str,
        recruiter_name: str,
        metrics: dict,
        top_candidates: list,
    ) -> dict:
        """Send a weekly digest email with metrics and top candidates."""
        candidates_html = ""
        for i, c in enumerate(top_candidates[:5], start=1):
            name = c.get("name", "Unknown")
            role = c.get("role", "")
            score = c.get("score", 0)
            candidates_html += f"""
            <tr>
              <td style="padding:10px 16px;border-bottom:1px solid #f3f4f6;font-weight:600;">#{i}</td>
              <td style="padding:10px 16px;border-bottom:1px solid #f3f4f6;">{name}</td>
              <td style="padding:10px 16px;border-bottom:1px solid #f3f4f6;color:#6b7280;">{role}</td>
              <td style="padding:10px 16px;border-bottom:1px solid #f3f4f6;">
                <span style="background:#EDE9FE;color:#7C3AED;padding:2px 10px;border-radius:12px;font-weight:700;">{score:.0f}</span>
              </td>
            </tr>"""

        html_body = f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f9fafb; margin: 0; padding: 0; }}
    .container {{ max-width: 640px; margin: 40px auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
    .header {{ background: linear-gradient(135deg, #7C3AED, #6D28D9); padding: 32px; }}
    .header h1 {{ color: white; margin: 0; font-size: 22px; }}
    .header p {{ color: rgba(255,255,255,0.8); margin: 6px 0 0; }}
    .metrics {{ display: grid; gap: 0; }}
    .metric-row {{ display: flex; }}
    .metric {{ flex: 1; padding: 24px; text-align: center; border-right: 1px solid #f3f4f6; border-bottom: 1px solid #f3f4f6; }}
    .metric:last-child {{ border-right: none; }}
    .metric-value {{ font-size: 32px; font-weight: 800; color: #7C3AED; }}
    .metric-label {{ font-size: 12px; color: #9ca3af; margin-top: 4px; text-transform: uppercase; letter-spacing: 0.05em; }}
    .section {{ padding: 24px 32px; }}
    .section h2 {{ margin: 0 0 16px; font-size: 16px; color: #1f2937; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th {{ text-align: left; padding: 8px 16px; font-size: 12px; color: #9ca3af; text-transform: uppercase; letter-spacing: 0.05em; border-bottom: 2px solid #f3f4f6; }}
    .footer {{ background: #f3f4f6; padding: 20px 32px; text-align: center; color: #9ca3af; font-size: 12px; }}
    .cta {{ display: inline-block; background: #7C3AED; color: white; text-decoration: none; padding: 12px 28px; border-radius: 8px; font-weight: 600; margin: 8px 0; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Weekly Digest</h1>
      <p>Good morning, {recruiter_name}! Here's what ARIA accomplished this week.</p>
    </div>
    <div style="display:flex;border-bottom:1px solid #f3f4f6;">
      <div class="metric">
        <div class="metric-value">{metrics.get('candidates_indexed', 0)}</div>
        <div class="metric-label">Indexed</div>
      </div>
      <div class="metric">
        <div class="metric-value">{metrics.get('shortlisted', 0)}</div>
        <div class="metric-label">Shortlisted</div>
      </div>
      <div class="metric">
        <div class="metric-value">{metrics.get('messages_sent', 0)}</div>
        <div class="metric-label">Sent</div>
      </div>
      <div class="metric">
        <div class="metric-value">{metrics.get('replies', 0)}</div>
        <div class="metric-label">Replies</div>
      </div>
    </div>
    <div class="section">
      <h2>Top New Matches This Week</h2>
      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>Candidate</th>
            <th>Role</th>
            <th>Score</th>
          </tr>
        </thead>
        <tbody>
          {candidates_html or '<tr><td colspan="4" style="padding:16px;text-align:center;color:#9ca3af;">No new matches this week</td></tr>'}
        </tbody>
      </table>
    </div>
    <div class="section" style="text-align:center;padding-top:8px;">
      <a href="{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/dashboard" class="cta">View Full Dashboard</a>
    </div>
    <div class="footer">
      <p>ARIA Recruitment Intelligence — Powered by Redrob</p>
      <p>You're receiving this because you're a recruiter on the ARIA platform.</p>
    </div>
  </div>
</body>
</html>
"""
        return await self.send_email(to, f"ARIA Weekly Digest — {datetime.now().strftime('%B %d, %Y')}", html_body)


email_service = EmailService()
