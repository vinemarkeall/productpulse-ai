# ProductPulse AI — Supabase Auth email setup

The Streamlit app handles Supabase email callbacks using one-time token hashes. This avoids PKCE code-verifier failures when the email is opened from a different browser context.

## 1. Set the project URL and redirect allowlist

In Supabase Dashboard → Authentication → URL Configuration:

- Site URL: `https://frvq8wzls62ycycdmnwc3t.streamlit.app`
- Add this exact URL to Redirect URLs: `https://frvq8wzls62ycycdmnwc3t.streamlit.app/**`

## 2. Set the email templates

In Authentication → Email Templates:

- Confirm signup: subject `Confirm your ProductPulse AI email`; paste the contents of `supabase/templates/confirmation.html`.
- Reset password: subject `Reset your ProductPulse AI password`; paste the contents of `supabase/templates/recovery.html`.

The links must retain the `token_hash` and `type` query parameters. Do not replace them with a PKCE `code` link or a link to the Supabase dashboard.

## 3. Configure email delivery before inviting beta users

Supabase's built-in email sender is restricted to project team email addresses and has a very low sending limit. For real customers, configure a custom SMTP provider under Project Settings / Authentication SMTP settings. Verify the sending domain and configure SPF, DKIM, and DMARC with the provider. Never put SMTP passwords in GitHub or app source code.

## 4. Test

- Create a new account using an email address not already registered.
- Confirm the email using the newest message.
- Sign in.
- Request a password reset and open the newest reset email.
- Set a new password and sign in with it.
- Check Supabase Auth logs for successful confirmation and recovery events.

Do not disable email confirmation as a workaround. Do not launch paid plans until these tests pass.
