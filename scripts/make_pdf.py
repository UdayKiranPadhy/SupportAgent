"""Generate data/password_reset_guide.pdf from text.

The assignment requires at least one instructional PDF in the knowledge base.
The PDF is committed to the repo; this script only needs to run when its content
changes (build-time only — `fpdf2` is not a runtime dependency).

Usage:  python scripts/make_pdf.py
"""
import os

from fpdf import FPDF
from fpdf.enums import XPos, YPos

OUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "password_reset_guide.pdf")

TITLE = "Password Reset and Account Recovery Guide"

# (heading, body) sections. Kept ASCII-friendly for the core PDF font.
SECTIONS = [
    (
        "Overview",
        "This guide explains how to reset your Acme Cloud password, recover access "
        "when you are locked out, and resolve sign-in problems caused by your "
        "browser. Most password issues are resolved in a few minutes with the steps "
        "below.",
    ),
    (
        "Resetting a Forgotten Password",
        "1. Go to the sign-in page and click 'Forgot password?'.\n"
        "2. Enter the email address on your account and submit.\n"
        "3. We email a password-reset link that is valid for 60 minutes. Check your "
        "spam folder if it does not arrive within a few minutes.\n"
        "4. Open the link, choose a new password (at least 12 characters, with a "
        "number and a symbol), and confirm it.\n"
        "5. You are signed out of other sessions and must sign in with the new "
        "password.",
    ),
    (
        "Account Lockout",
        "After 5 failed sign-in attempts the account is temporarily locked for 15 "
        "minutes to protect it. Wait for the lockout to clear, then reset your "
        "password using the steps above rather than guessing again. Repeated lockouts "
        "usually mean a saved password in your browser is out of date.",
    ),
    (
        "Multi-Factor Authentication (MFA)",
        "If MFA is enabled you will be asked for a 6-digit code after your password. "
        "Use your authenticator app, or one of your one-time recovery codes if you "
        "do not have the device. If you have lost both the device and the recovery "
        "codes, an account specialist must verify your identity before MFA can be "
        "reset - this cannot be done self-service.",
    ),
    (
        "Sign-In Page Will Not Load",
        "If the password page or dashboard appears blank or frozen, clear your "
        "browser cookies and cached files, then fully close and reopen the browser:\n"
        "- Chrome/Edge: Settings > Privacy and security > Clear browsing data > "
        "select Cookies and Cached images and files > All time > Clear data.\n"
        "- Firefox: Settings > Privacy & Security > Cookies and Site Data > Clear "
        "Data.\n"
        "- Safari: Settings > Privacy > Manage Website Data > Remove All.\n"
        "Then try a hard refresh (Ctrl+Shift+R or Cmd+Shift+R) and sign in again. "
        "Trying an incognito window or disabling extensions also helps.",
    ),
    (
        "Still Locked Out",
        "If you cannot receive the reset email (for example the mailbox is no longer "
        "accessible) or you share the account, contact support. For security, identity "
        "verification is required before access to an account can be restored manually.",
    ),
]


def _cell(pdf, h, text):
    """multi_cell that always returns the cursor to the left margin on the next
    line (fpdf2 2.8 otherwise leaves x at the right margin → zero width)."""
    pdf.multi_cell(0, h, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def build() -> str:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 18)
    _cell(pdf, 10, TITLE)
    pdf.ln(2)
    pdf.set_font("Helvetica", "I", 10)
    _cell(pdf, 6, "Acme Cloud Help Desk - Knowledge Base Article")
    pdf.ln(4)

    for heading, body in SECTIONS:
        pdf.set_font("Helvetica", "B", 13)
        _cell(pdf, 8, heading)
        pdf.set_font("Helvetica", "", 11)
        _cell(pdf, 6, body)
        pdf.ln(3)

    out = os.path.normpath(OUT_PATH)
    pdf.output(out)
    return out


if __name__ == "__main__":
    path = build()
    print(f"Wrote {path}")
