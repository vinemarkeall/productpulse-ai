# ProductPulse AI — launch marketing and pricing plan

## Positioning
**Promise:** Make clearer product decisions before spending money on inventory or ads.

**Initial audience:** beginner and part-time marketplace sellers researching their first few product ideas who need a simple way to organize competitor observations and estimate unit economics.

Do not position ProductPulse as a proven winning-product detector, automated Amazon sales estimator, or AI system that guarantees demand. The current product uses user-entered competitor information, Google Trends relative interest, and transparent calculations/heuristics.

## Recommended launch offer

| Tier | Price | Includes |
|---|---:|---|
| Free | $0 | Research workspace, cost calculator, manual competitor tracker, relative Google Trends signal when available, downloads, 2 saved reports/month, and comparisons for up to 2 candidates |
| Premium monthly | $14.99/month | Everything in Free, plus unlimited saved reports, saved product comparisons, a personal product watchlist, full research history, saved-report comparisons, and deeper AI product assessments; compare up to 8 ideas at once |
| Premium annual | $149.99/year | Same Premium access; equivalent to about $12.50/month, saving about 17% versus 12 monthly payments |

These are test prices, not proven optimal prices. Validate the value with active users before opening paid checkout. Premium's core promise is a more complete decision workflow: synthesize demand, competition, and unit economics; compare more ideas; and keep reusable research organized. AI recommendations must use only supplied data and state when evidence is missing.

Stripe setup: create recurring Stripe prices that exactly match the displayed offer. Add IDs to STRIPE_PRICE_ID_MONTHLY and STRIPE_PRICE_ID_YEARLY. The displayed labels can be changed with PREMIUM_MONTHLY_DISPLAY and PREMIUM_YEARLY_DISPLAY. Keep Stripe in test mode until checkout, webhook, cancellation, and account entitlement tests pass. The app also requires STRIPE_BILLING_READY=true, LEGAL_PAGES_APPROVED=true, and SUPPORT_EMAIL to be set in Streamlit secrets before Premium checkout is shown. Keep both approval flags false until the webhook is deployed and tested, customer-facing legal pages are complete and reviewed, and support contact details are live.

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
- Days 15–21 — convert: ask active free users what would make Premium worth paying for. Test the $14.99 monthly / $149.99 annual offer; learn objections before discounting.
- Days 22–30 — retain: follow up with users who saved reports, ask what decision the report helped them make, improve the most-used workflow, and request permission before using testimonials.

## Weekly metrics
Track visitor-to-signup conversion, signup-to-first-research completion, first-report saves, free-to-paid conversion, monthly churn, support requests, failed checkouts, and acquisition cost per paying customer.

Do not scale paid ads until organic acquisition shows that people complete research, return, and pay. At $14.99/month, ad acquisition can quickly consume the gross margin.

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


## Customer-ready sales process

### The first offer
Lead with the Free plan and a concrete outcome: "Build one product research report and see the costs that affect your estimated profit." Avoid leading with an AI claim. The current product is a guided research workspace, not an automated sales-data platform.

### Landing-page conversion path
1. Visitor understands the audience and promise in the first screen.
2. Visitor sees the three-step workflow and exact Free/Premium limits before creating an account.
3. Visitor creates a Free account without entering a card.
4. First session guides the user to research one product, enter at least one competitor, complete the cost calculator, and save a report.
5. After the first saved report, explain the Free limit and show Premium as an optional upgrade—not a forced interruption.

### Founder-led beta outreach
Contact 20–30 beginner or part-time sellers individually. Ask for feedback and offer free access while testing. Suggested message:

"Hey — I’m building ProductPulse AI, a simple workspace for comparing product listings, estimating profit after costs, and saving product research. I’m looking for a few beginner sellers to try it and tell me where it’s confusing or not useful. Would you be open to testing it? No pressure to buy or leave a review."

Do not send bulk spam, imply an endorsement, or offer rewards for positive reviews. Ask permission before quoting feedback.

### Activation checklist
For each beta user, record whether they:
- Created and confirmed an account.
- Started a product research session.
- Added at least one competitor listing they personally checked.
- Entered realistic product, shipping, and fee assumptions.
- Saved or exported a report.
- Returned within seven days.
- Can explain what they would pay for and why.

### Pricing decision rules
Keep $14.99/month and $149.99/year as hypotheses until tested. Interview at least 10 target users and observe actual usage from 20–30 beta users. Ask what job the tool helped them complete, what they currently use, and what would make them pay. Do not infer willingness to pay from compliments or survey answers alone. If users do not repeatedly save reports, improve the product's recurring value before discounting or buying ads.

Premium is designed around repeat decision-making: unlimited saved reports, persistent product comparisons, product watchlists with target prices and notes, searchable research history, saved-report comparisons, and AI assessments that explain strengths, weaknesses, risks, and validation steps. Compare up to 8 product candidates at once. Do not market it as automated marketplace intelligence. AI must clearly label manual competitor observations, relative Trends data, and calculated estimates. Before scaling paid acquisition, validate that customers use these features repeatedly and consider adding change history and reliable permitted data integrations.

### Weekly founder dashboard
Track counts and rates separately:
- Landing-page visits.
- Account signups and confirmed emails.
- First research sessions.
- First saved reports.
- 7-day returning users.
- Upgrade clicks and completed paid checkouts (only after billing is live).
- Cancellations, refunds, and support issues.

A useful early signal is not raw traffic; it is whether new users complete a report and return to use the workflow again.


## First $1,000/month acquisition system

At $14.99/month, 100 active monthly subscribers represent $1,499 in gross monthly recurring revenue before Stripe fees, refunds, taxes, and operating costs. This is a target, not a forecast. The first milestone is 10 paying users; then 25, 50, and 100.

### Weekly operating rhythm (5–10 hours)

- 2 hours: make one complete product teardown using a real product and show the demand, competition, and profit trade-offs.
- 2 hours: publish and repurpose four short clips across TikTok, Reels, and Shorts.
- 2 hours: personally invite and onboard 5–10 relevant beginner sellers; ask them to complete one report.
- 1 hour: interview users and record objections, missing data, and feature requests.
- 1–3 hours: fix the biggest activation or retention problem and review the funnel.

### Funnel to measure

1. Reach: short videos, search articles, helpful community answers, and direct outreach.
2. Visit: send every CTA to the free workspace, not straight to checkout.
3. Activate: get a new user to research one product, enter at least one competitor observation, complete costs, and save a report.
4. Return: follow up after 3–7 days and help them compare a second idea or revisit assumptions.
5. Upgrade: show Premium when a user hits the 2-report or 2-product comparison limit, or requests AI analysis / saved-report comparisons. Explain the benefit before presenting price.
6. Retain: use feedback and saved research to improve the repeat workflow; make cancellation and support straightforward.

### Content series that sells the workflow

- "Would you sell this?" — one product, three competitor observations, realistic costs, and a cautious conclusion.
- "The margin trap" — demonstrate how shipping, fees, ads, returns, and other costs change profit per order.
- "Two products, one decision" — use the comparison table and explain why the highest score is not a guarantee.
- "What the data cannot tell you" — teach why Trends is not sales volume and why manual competitor observations are not verified market-wide data.
- "Product research in 60 seconds" — show the actual end-to-end workflow, including saving and organizing a report.

Use one CTA per post: "Build your free ProductPulse report." Be transparent that the founder operates the product. Never fake results, customer quotes, sales volumes, or scarcity.

### First 30 customer conversations

- Start with 10 interviews before trying to sell. Ask how they currently research, what they distrust, and what they would need to see before buying inventory.
- Invite 20–30 qualified testers to use the app on a real product idea. Track whether they finish and save a report.
- Ask active users to test the new comparison and AI features. Do not ask for a positive review; ask what was useful, confusing, or missing.
- Offer Premium access for feedback only with clear disclosure and no condition that feedback be positive.
- Keep a simple spreadsheet of source, signup, first report, second visit, upgrade click, paid conversion, and cancellation.

Do not spend on ads until organic users complete reports, return, and demonstrate willingness to pay. At this price point, paid acquisition can consume revenue quickly.
