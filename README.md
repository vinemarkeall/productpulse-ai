# ProductPulse AI

A Streamlit product-research workspace for competitor notes, Google Trends signals, unit-economics estimates, and saved reports.

## Deploy and configure

1. Deploy this repository with Streamlit Community Cloud using `app.py` as the entry point.
2. Add the following to Streamlit app secrets (never commit credentials to Git):
   ```toml
   SUPABASE_URL = "https://YOUR_PROJECT.supabase.co"
   SUPABASE_KEY = "YOUR_SUPABASE_ANON_OR_PUBLISHABLE_KEY"
   APP_URL = "https://YOUR-APP.streamlit.app"
   SUPPORT_EMAIL = "support@YOUR-DOMAIN.com"
   PUBLIC_BETA_MODE = "true"
   # Required to generate Premium AI assessments:
   OPENAI_API_KEY = "YOUR_OPENAI_API_KEY"
   OPENAI_MODEL = "gpt-4o-mini"
   ```
3. Use the Supabase anon/publishable key in Streamlit, never the service-role key.
4. Run `supabase/schema.sql` in Supabase SQL Editor.
5. Add the exact Streamlit URL to Supabase Authentication > URL Configuration > Redirect URLs.
6. Configure email confirmation, password-reset templates, and reliable SMTP before public launch.


## Recovering an inactive Supabase project

Supabase Free projects may be paused after a 7-day period of low database activity. See the [official project-pausing guide](https://supabase.com/docs/guides/platform/free-project-pausing) for current eligibility and restore instructions.

If the app reports database or authentication errors:

1. Open the Supabase Dashboard and select the **existing project referenced by the app's `SUPABASE_URL`**. Confirm its project reference and region before taking action.
2. If that project is paused, use **Resume project** in the dashboard and wait until its status is `ACTIVE_HEALTHY` before running database checks or testing the app.
3. Privately compare the project reference in the dashboard with the host in Streamlit's `SUPABASE_URL`. Never paste `SUPABASE_KEY`, service-role keys, access tokens, or the complete Streamlit secrets into an issue, chat, screenshot, or log.
4. Do not create a replacement project or point the app at a different active project as a quick fix. That can make existing customer data appear missing and can split authentication, database, and billing records. A project switch requires an intentional migration plan, verified backups, schema and RLS checks, auth redirect updates, Edge Function configuration, and account-level testing.
5. After the existing project is healthy, inspect its current tables and migration history before applying SQL. Do not blindly rerun `supabase/schema.sql` against an established customer database; use it for a new environment and verify the resulting RLS policies.
6. Run the Supabase security, performance, and health advisors only after the project is healthy. Treat an unavailable or incomplete advisor response as inconclusive, not as a clean assessment.
7. Test email confirmation, login, logout, password reset, and two-account data isolation. Then test report creation, reload, export, and deletion with non-production test accounts where possible.
8. Review Streamlit and Supabase logs for the underlying failure without copying credentials or raw secret values into support messages.

A few real database requests each day may help a Free project remain active, but Supabase does not guarantee that this prevents pausing. Do not generate artificial customer traffic. If customers will rely on continuous availability, compare the current paid-plan options and operating cost before launch.

## Data security

The SQL schema creates customer tables and enables Row Level Security (RLS). Customers can only read/write their own competitor and report records. Subscription records are read-only to customers and are updated by the signed Stripe webhook.

Do not launch with customer data until the schema is applied and the RLS tests pass. Never expose the Supabase service-role key in Streamlit secrets or client-visible code.

## Stripe subscriptions (test mode first)

Add these to Streamlit secrets after creating monthly and annual recurring prices in Stripe:
```toml
STRIPE_SECRET_KEY = "sk_test_..."
STRIPE_PRICE_ID_MONTHLY = "price_..."
STRIPE_PRICE_ID_YEARLY = "price_..."
```

Deploy `supabase/functions/stripe-webhook/index.ts` with:
- `STRIPE_SECRET_KEY`
- `STRIPE_WEBHOOK_SECRET`
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY` (Edge Function only; never put this in Streamlit)

Configure the Stripe webhook URL:
`https://YOUR_PROJECT.supabase.co/functions/v1/stripe-webhook`

Subscribe to:
- `checkout.session.completed`
- `customer.subscription.created`
- `customer.subscription.updated`
- `customer.subscription.deleted`
- `customer.subscription.paused`
- `customer.subscription.resumed`

The webhook verifies Stripe signatures and syncs subscription status. Test successful checkout, renewal/update, and cancellation before enabling paid entitlements or using live keys.

## Legal and customer support

Draft policy templates are included at `legal/PRIVACY_POLICY_DRAFT.md` and `legal/TERMS_OF_SERVICE_DRAFT.md`, and are shown in the in-app Legal & support page. They contain placeholders and are not final legal documents. Replace every placeholder, verify all data practices and commercial terms, add `SUPPORT_EMAIL` to Streamlit secrets, and obtain appropriate legal review before launch.

## Before charging customers

- Test signup, email confirmation, login, logout, and password reset on the deployed URL.
- Test two accounts and confirm neither can access the other's records.
- Create, save, reload, and download reports.
- Complete Stripe test checkout and cancellation; confirm the webhook updates the correct account.
- Add your business identity, contact details, privacy policy, terms, refund/cancellation policy, and support process. Have terms reviewed for your business and jurisdiction.
- Never describe marketplace links or Google Trends as verified sales data. Competitor listings are user-entered and Trends is relative search interest.

## Product features and data transparency

- Research reports combine Google Trends relative interest, manually entered competitor observations, and estimated per-sale unit economics.
- The AI product assessment uses only the report values and competitor notes supplied by the user. It explains strengths, weaknesses, risks, evidence gaps, and next validation steps; it does not independently verify marketplace facts or forecast sales.
- Product comparisons support up to 2 candidates on Free and up to 8 when Premium features are available. Saved research reports can also be compared side by side.
- Saved reports support optional research groups/tags and notes.

Marketplace links open public search pages; competitor data is entered by the customer and is not automatically verified. Google Trends is relative interest, not sales volume. Profit and opportunity values are estimates, not guarantees. Do not advertise automated marketplace scraping or guaranteed winning products. If OPENAI_API_KEY is absent, AI assessments are unavailable until the app owner adds it to Streamlit secrets.

## Automated checks

Run `python -m compileall -q .` and `pytest -q`.

## Pricing display and launch marketing

The recommended early-access offer is $14.99/month or $149.99/year. Create Stripe recurring prices at those exact amounts before setting STRIPE_PRICE_ID_MONTHLY and STRIPE_PRICE_ID_YEARLY. Optional Streamlit display overrides are PREMIUM_MONTHLY_DISPLAY and PREMIUM_YEARLY_DISPLAY; keep these labels consistent with the actual Stripe prices. The launch marketing plan, 30-day schedule, content strategy, and revenue scenarios are in MARKETING_PLAN.md. These prices should be validated with customer interviews and conversion data before being treated as permanent.


## Free early-access launch mode

Keep `PUBLIC_BETA_MODE = "true"` in Streamlit secrets while inviting initial users. This keeps paid checkout hidden even if Stripe credentials are present. Do not switch it to `false` until the Stripe webhook, test checkout/cancellation, legal documents, support contact, and account-entitlement checks have all been completed. Product comparisons are stored in `public.product_comparison_candidates`; apply the current `supabase/schema.sql` to new environments so the table and account-scoped RLS policies are created.
