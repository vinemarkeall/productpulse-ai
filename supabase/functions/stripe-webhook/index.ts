import Stripe from "https://esm.sh/stripe@23.2.0?target=deno";
import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const stripe = new Stripe(Deno.env.get("STRIPE_SECRET_KEY") ?? "", {
  apiVersion: "2026-11-18.endive",
});
const cryptoProvider = Stripe.createSubtleCryptoProvider();

Deno.serve(async (req) => {
  if (req.method !== "POST") return new Response("Method not allowed", { status: 405 });

  const signature = req.headers.get("stripe-signature");
  const webhookSecret = Deno.env.get("STRIPE_WEBHOOK_SECRET");
  const supabaseUrl = Deno.env.get("SUPABASE_URL");
  const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");

  if (!signature || !webhookSecret || !supabaseUrl || !serviceRoleKey || !Deno.env.get("STRIPE_SECRET_KEY")) {
    return new Response("Webhook is not configured", { status: 500 });
  }

  const rawBody = await req.text();
  let event: Stripe.Event;
  try {
    event = await stripe.webhooks.constructEventAsync(rawBody, signature, webhookSecret, undefined, cryptoProvider);
  } catch (err) {
    console.error("Stripe signature verification failed", err);
    return new Response("Invalid signature", { status: 400 });
  }

  const supabase = createClient(supabaseUrl, serviceRoleKey, {
    auth: { persistSession: false, autoRefreshToken: false },
  });

  try {
    if (event.type === "checkout.session.completed" || event.type === "checkout.session.async_payment_succeeded") {
      const session = event.data.object as Stripe.Checkout.Session;
      const userId = session.metadata?.supabase_user_id ?? session.client_reference_id;
      if (!userId || !session.subscription) {
        return new Response("Checkout session is missing user or subscription metadata", { status: 400 });
      }
      const subscription = await stripe.subscriptions.retrieve(String(session.subscription));
      const priceId = subscription.items.data[0]?.price.id ?? null;
      const { error } = await supabase.from("subscriptions").upsert({
        user_id: userId,
        stripe_customer_id: String(session.customer),
        stripe_subscription_id: subscription.id,
        stripe_price_id: priceId,
        status: subscription.status,
        current_period_end: new Date(subscription.current_period_end * 1000).toISOString(),
        cancel_at_period_end: subscription.cancel_at_period_end,
        updated_at: new Date().toISOString(),
      }, { onConflict: "user_id" });
      if (error) throw error;
    }

    if (event.type === "customer.subscription.created" ||
        event.type === "customer.subscription.updated" ||
        event.type === "customer.subscription.deleted" ||
        event.type === "customer.subscription.paused" ||
        event.type === "customer.subscription.resumed") {
      const eventSubscription = event.data.object as Stripe.Subscription;
      // Fetch the current Stripe state so delayed/out-of-order events cannot
      // overwrite a newer subscription status in the ProductPulse database.
      const subscription = await stripe.subscriptions.retrieve(eventSubscription.id);
      const userId = subscription.metadata?.supabase_user_id;
      if (!userId) {
        console.error("Subscription event has no supabase_user_id metadata", subscription.id);
        return new Response("Subscription metadata missing", { status: 400 });
      }
      const { error } = await supabase.from("subscriptions").upsert({
        user_id: userId,
        stripe_customer_id: String(subscription.customer),
        stripe_subscription_id: subscription.id,
        stripe_price_id: subscription.items.data[0]?.price.id ?? null,
        status: subscription.status,
        current_period_end: new Date(subscription.current_period_end * 1000).toISOString(),
        cancel_at_period_end: subscription.cancel_at_period_end,
        updated_at: new Date().toISOString(),
      }, { onConflict: "user_id" });
      if (error) throw error;
    }

    return new Response(JSON.stringify({ received: true }), {
      status: 200,
      headers: { "content-type": "application/json" },
    });
  } catch (err) {
    console.error("Could not sync subscription", err);
    return new Response("Subscription sync failed", { status: 500 });
  }
});
