# Single Sign-On (SSO) and Multi-Factor Authentication (MFA)

## Multi-Factor Authentication

MFA adds a second step at sign-in. Enable it under **Settings → Security → Two-factor
authentication**.

- **Authenticator app (recommended):** scan the QR code with an app such as Google
  Authenticator or Authy, then enter the 6-digit code to confirm.
- **Recovery codes:** when you enable MFA you receive ten one-time recovery codes.
  Store them somewhere safe — they are the way back in if you lose your device.

### Lost MFA Device

If you cannot use your authenticator, sign in with a recovery code, then disable
and re-enable MFA with the new device. If you have lost both your device and your
recovery codes, an account specialist must verify your identity before resetting
MFA — this cannot be done self-service for security reasons.

## Single Sign-On (Enterprise)

SSO via SAML 2.0 and OIDC is available on Enterprise plans.

1. Under **Settings → Security → SSO**, choose SAML or OIDC.
2. Exchange metadata with your identity provider (Okta, Azure AD, Google
   Workspace, etc.).
3. Map the provider's email attribute to the Acme Cloud user email.
4. Test with one account before enforcing SSO for the whole workspace.

When SSO enforcement is on, members sign in only through your identity provider,
and local passwords are disabled.
