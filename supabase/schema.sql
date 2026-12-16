-- ProductPulse AI production data foundation
-- Run this in Supabase SQL Editor before inviting customers.
-- Uses Supabase Auth user IDs and Row Level Security for customer-owned data.

create extension if not exists pgcrypto;

create table if not exists public.competitors (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  product text not null check (char_length(product) between 1 and 160),
  brand text not null check (char_length(brand) between 1 and 160),
  price numeric(12,2) not null check (price >= 0),
  rating numeric(3,2) not null default 0 check (rating between 0 and 5),
  reviews integer not null default 0 check (reviews >= 0),
  marketplace text not null default 'Other',
  created_at timestamptz not null default now()
);

create table if not exists public.research_reports (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  product text not null check (char_length(product) between 1 and 160),
  report jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists public.subscriptions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null unique references auth.users(id) on delete cascade,
  stripe_customer_id text unique,
  stripe_subscription_id text unique,
  stripe_price_id text,
  status text not null default 'inactive',
  current_period_end timestamptz,
  cancel_at_period_end boolean not null default false,
  updated_at timestamptz not null default now()
);

-- Bring older installations forward without dropping customer records.
alter table public.competitors
  add column if not exists user_id uuid references auth.users(id) on delete cascade,
  add column if not exists product text,
  add column if not exists brand text,
  add column if not exists price numeric(12,2),
  add column if not exists rating numeric(3,2) default 0,
  add column if not exists reviews integer default 0,
  add column if not exists marketplace text default 'Other',
  add column if not exists created_at timestamptz default now();

alter table public.research_reports
  add column if not exists user_id uuid references auth.users(id) on delete cascade,
  add column if not exists product text,
  add column if not exists report jsonb default '{}'::jsonb,
  add column if not exists created_at timestamptz default now();

-- Existing installations may have had nullable legacy columns. The app
-- always supplies these values; enforce the same ownership/data contract.
alter table public.competitors
  alter column user_id set not null,
  alter column product set not null,
  alter column brand set not null,
  alter column price set not null,
  alter column rating set not null,
  alter column reviews set not null,
  alter column marketplace set not null,
  alter column created_at set not null;

create index if not exists competitors_user_product_created_idx
  on public.competitors(user_id, product, created_at desc);
create index if not exists reports_user_created_idx
  on public.research_reports(user_id, created_at desc);

alter table public.competitors enable row level security;
alter table public.research_reports enable row level security;
alter table public.subscriptions enable row level security;

drop policy if exists "Users can read their own competitors" on public.competitors;
create policy "Users can read their own competitors"
  on public.competitors for select to authenticated
  using ((select auth.uid()) = user_id);
drop policy if exists "Users can add their own competitors" on public.competitors;
create policy "Users can add their own competitors"
  on public.competitors for insert to authenticated
  with check ((select auth.uid()) = user_id);
drop policy if exists "Users can update their own competitors" on public.competitors;
create policy "Users can update their own competitors"
  on public.competitors for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);
drop policy if exists "Users can delete their own competitors" on public.competitors;
create policy "Users can delete their own competitors"
  on public.competitors for delete to authenticated
  using ((select auth.uid()) = user_id);

drop policy if exists "Users can read their own reports" on public.research_reports;
create policy "Users can read their own reports"
  on public.research_reports for select to authenticated
  using ((select auth.uid()) = user_id);
drop policy if exists "Users can add their own reports" on public.research_reports;
create policy "Users can add their own reports"
  on public.research_reports for insert to authenticated
  with check ((select auth.uid()) = user_id);
drop policy if exists "Users can delete their own reports" on public.research_reports;
create policy "Users can delete their own reports"
  on public.research_reports for delete to authenticated
  using ((select auth.uid()) = user_id);

-- Subscription records are written only by the Stripe webhook using the
-- Supabase service-role key. Signed-in customers may only read their own row.
drop policy if exists "Users can read their own subscription" on public.subscriptions;
create policy "Users can read their own subscription"
  on public.subscriptions for select to authenticated
  using ((select auth.uid()) = user_id);

-- Explicitly remove anonymous access and ensure customers cannot write
-- subscription entitlements. Only the Edge Function's service-role client
-- (used after Stripe signature verification) may create or change these rows.
revoke all on table public.competitors, public.research_reports, public.subscriptions from anon;
revoke all on table public.subscriptions from authenticated;

grant select, insert, update, delete on public.competitors to authenticated;
grant select, insert, delete on public.research_reports to authenticated;
grant select on public.subscriptions to authenticated;

-- Persistent, account-owned product comparison candidates.
create table if not exists public.product_comparison_candidates (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 160),
  selling_price numeric(12,2) not null check (selling_price > 0),
  supplier_cost numeric(12,2) not null check (supplier_cost >= 0),
  shipping numeric(12,2) not null default 0 check (shipping >= 0),
  fees numeric(12,2) not null default 0 check (fees >= 0),
  ads numeric(12,2) not null default 0 check (ads >= 0),
  returns_cost numeric(12,2) not null default 0 check (returns_cost >= 0),
  other_costs numeric(12,2) not null default 0 check (other_costs >= 0),
  competitor_price numeric(12,2) check (competitor_price > 0),
  demand_rating integer not null default 50 check (demand_rating between 0 and 100),
  competition_rating integer not null default 50 check (competition_rating between 0 and 100),
  created_at timestamptz not null default now()
);
-- Safely add the expanded cost fields to existing installations too.
alter table public.product_comparison_candidates
  add column if not exists returns_cost numeric(12,2) not null default 0 check (returns_cost >= 0),
  add column if not exists other_costs numeric(12,2) not null default 0 check (other_costs >= 0);
create index if not exists product_comparison_user_created_idx
  on public.product_comparison_candidates(user_id, created_at desc);
alter table public.product_comparison_candidates enable row level security;
drop policy if exists "Users can read their own comparison candidates" on public.product_comparison_candidates;
create policy "Users can read their own comparison candidates"
  on public.product_comparison_candidates for select to authenticated
  using ((select auth.uid()) = user_id);
drop policy if exists "Users can add their own comparison candidates" on public.product_comparison_candidates;
create policy "Users can add their own comparison candidates"
  on public.product_comparison_candidates for insert to authenticated
  with check ((select auth.uid()) = user_id);
drop policy if exists "Users can delete their own comparison candidates" on public.product_comparison_candidates;
create policy "Users can delete their own comparison candidates"
  on public.product_comparison_candidates for delete to authenticated
  using ((select auth.uid()) = user_id);
grant select, insert, delete on public.product_comparison_candidates to authenticated;


-- Premium product watchlist. Each row is private to its owning account.
create table if not exists public.product_watchlist (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  product text not null check (char_length(product) between 1 and 160),
  target_price numeric(12,2) check (target_price is null or target_price > 0),
  notes text not null default '' check (char_length(notes) <= 1000),
  created_at timestamptz not null default now()
);
create index if not exists product_watchlist_user_created_idx
  on public.product_watchlist(user_id, created_at desc);
alter table public.product_watchlist enable row level security;
drop policy if exists "Users can read their own watchlist" on public.product_watchlist;
create policy "Users can read their own watchlist"
  on public.product_watchlist for select to authenticated
  using ((select auth.uid()) = user_id);
drop policy if exists "Users can add their own watchlist items" on public.product_watchlist;
create policy "Users can add their own watchlist items"
  on public.product_watchlist for insert to authenticated
  with check ((select auth.uid()) = user_id);
drop policy if exists "Users can delete their own watchlist items" on public.product_watchlist;
create policy "Users can delete their own watchlist items"
  on public.product_watchlist for delete to authenticated
  using ((select auth.uid()) = user_id);
revoke all on table public.product_watchlist from anon, authenticated;
grant select, insert, delete on table public.product_watchlist to authenticated;
