# ProductPulse AI — launch marketing and pricing plan

## Positioning
**Promise:** Make clearer product decisions before spending money on inventory or ads.

**Initial audience:** beginner and part-time marketplace sellers researching their first few product ideas who need a simple way to organize competitor observations and estimate unit economics.

Do not position ProductPulse as a proven winning-product detector, automated Amazon sales estimator, or AI system that guarantees demand. The current product uses user-entered competitor information, Google Trends relative interest, and transparent calculations/heuristics.

## Recommended launch offer

| Tier | Price | Includes |
|---|---:|---|
| Free | $0 | Core research workspace, profit calculator, marketplace search links, downloads, and 2 saved reports/month |
| Premium monthly | $9.99/month | Everything in Free and unlimited saved reports |
| Premium annual | $99/year | Same Premium access; equivalent to $8.25/month, about 17% below 12 monthly payments |

These are test prices, not proven optimal prices. Keep the offer simple until customers repeatedly use the product. The current Premium feature set is intentionally narrow, so do not price it like an established intelligence suite.

Stripe setup: create recurring Stripe prices that exactly match the displayed offer. Add IDs to STRIPE_PRICE_ID_MONTHLY and STRIPE_PRICE_ID_YEARLY. The displayed labels can be changed with PREMIUM_MONTHLY_DISPLAY and PREMIUM_YEARLY_DISPLAY. Keep Stripe in test mode until checkout, webhook, cancellation, and account entitlement tests pass.

## Customer acquisition

### 1. Founder-led short-form content
Publish 4 useful short videos per week on TikTok, Instagram Reels, and YouTube Shorts. Reuse each vertical video across platforms.

Content pillars:
- Product teardown: compare three competitor listings for one everyday product.
- Profit reality check: show how shipping, marketplace fees, returns, and ad spend can erase a headline margin.
- Research walkthrough: demonstrate the actual ProductPulse workflow, including what it does and does not verify.
- Beginner mistakes: explain why Google Trends is not sales volume and why review count alone does not prove opportunity.

Each video should teach one thing, show the tool briefly, and use one CTA: “Try the free ProductPulse research workspace.” Avoid income claims, fake urgency, and fabricated success stories.

### 2. Search-led content
Publish one useful article per week targeting beginner questions:
- How to calculate ecommerce profit per order
- Product research checklist for beginners
- How to compare competitor prices without guessing
- Google Trends for product research: what the 0–100 score means
- Hidden costs to include before buying inventory

Include an original worked example, real product screenshots, a free-plan CTA, and links to related guides. Do not claim ProductPulse ranks products using verified sales data.

### 3. Communities and partnerships
Answer relevant seller-community questions without spamming. Share templates/checklists first and disclose your relationship to ProductPulse when mentioning it. Offer a few beginner seller educators or newsletter creators free Premium access for honest feedback—not positive reviews.

### 4. Referral loop
After a user saves their first report, invite them to share the free tool with one seller friend. Track referrals manually at first. Do not advertise a referral reward until attribution and fraud controls exist.

## 30-day launch schedule
- Days 1–7 — validate: interview 10 beginner sellers about their current tools, frustrations, and willingness to pay $9.99 for the current workflow. Fix onboarding friction.
- Days 8–14 — publish: release 4 short videos and 1 search article; invite 20–30 qualified beta users; watch signup and research drop-off.
- Days 15–21 — convert: ask active free users what would make Premium worth paying for. Test the $9.99 monthly / $99 annual offer; learn objections before discounting.
- Days 22–30 — retain: follow up with users who saved reports, ask what decision the report helped them make, improve the most-used workflow, and request permission before using testimonials.

## Weekly metrics
Track visitor-to-signup conversion, signup-to-first-research completion, first-report saves, free-to-paid conversion, monthly churn, support requests, failed checkouts, and acquisition cost per paying customer.

Do not scale paid ads until organic acquisition shows that people complete research, return, and pay. At $9.99/month, ad acquisition can quickly consume the gross margin.

## Revenue scenarios
Gross recurring revenue before payment fees, refunds, taxes, and operating costs:

| Paying Premium users | Monthly-plan equivalent |
|---:|---:|
| 25 | $249.75/month |
| 50 | $499.50/month |
| 100 | $999/month |
| 250 | $2,497.50/month |

These are scenarios, not forecasts. Annual prepayments improve cash flow but should be recognized over the service period for accounting.

## Features that can justify higher pricing later
1. Guided onboarding for the first research report.
2. Saved product watchlists and change history.
3. Branded reports and side-by-side comparisons.
4. Reliable, permitted data integrations that provide verifiable marketplace signals.
5. Team workspaces and collaboration.

A higher tier should be tied to real delivered capabilities, not simply a higher price.

## Trust and compliance
Explain that competitor information is manually entered, Google Trends is relative search interest, and profit/opportunity figures are estimates. Never promise a winning product, guaranteed income, or a specific return. Complete privacy, terms, refund/cancellation, and support details before accepting live payments.
