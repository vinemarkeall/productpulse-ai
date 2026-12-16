-- Add the account-owned ProductPulse product watchlist.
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
