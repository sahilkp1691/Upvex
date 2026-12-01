<script>
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { get, post } from '$lib/api.js';
	import { currentUser, userLoaded, pushToast } from '$lib/stores.js';

	let org = $state(null);
	let plans = $state(null);
	let seats = $state(5);
	let selected = $state('business');
	let loading = $state(true);
	let busy = $state(false);

	function pricePrefix(plan) {
		const code = (plan?.currency || 'gbp').toLowerCase();
		if (code === 'gbp') return '£';
		if (code === 'usd') return '$';
		return `${code.toUpperCase()} `;
	}

	$effect(() => {
		if (!$userLoaded) return;
		if (!$currentUser) {
			goto('/auth');
			return;
		}
		load();
	});

	$effect(() => {
		const checkout = page.url.searchParams.get('checkout');
		if (checkout === 'success') pushToast('Checkout complete', 'Seats will sync shortly.', 'success');
		if (checkout === 'cancel') pushToast('Checkout canceled', '', 'info');
	});

	async function load() {
		loading = true;
		try {
			const [mine, p] = await Promise.all([get('/orgs/mine'), get('/billing/plans')]);
			if (!mine.organization) {
				goto('/org');
				return;
			}
			org = mine.organization;
			plans = p;
			seats = Math.max(5, org.seat_limit || 5);
			selected = org.plan_tier === 'team' ? 'team' : 'business';
		} catch (err) {
			pushToast('Billing load failed', err.message, 'error');
		} finally {
			loading = false;
		}
	}

	async function checkout() {
		busy = true;
		try {
			const res = await post('/billing/checkout', {
				organization_id: org.id,
				plan: selected,
				seats
			});
			if (res.checkout_url) window.location.href = res.checkout_url;
		} catch (err) {
			pushToast('Checkout failed', err.message, 'error');
		} finally {
			busy = false;
		}
	}

	async function openPortal() {
		busy = true;
		try {
			const res = await post('/billing/portal', { organization_id: org.id });
			if (res.portal_url) window.location.href = res.portal_url;
		} catch (err) {
			pushToast('Portal failed', err.message, 'error');
		} finally {
			busy = false;
		}
	}
</script>

<svelte:head><title>Billing — Upvex</title></svelte:head>

<div class="page narrow">
	<div class="crumb"><a href="/org">Team</a> / Billing</div>
	<h1>Billing</h1>

	{#if loading}
		<p class="faint">Loading...</p>
	{:else if org}
		<p class="muted">
			Current: <strong>{org.plan_tier}</strong> · {org.seat_count}/{org.seat_limit} seats ·
			{org.subscription_status}
		</p>

		{#if !plans?.stripe_configured}
			<p class="notice">
				Stripe keys are not configured on this server. You can still trial locally; add
				<code>STRIPE_*</code> env vars for live checkout.
			</p>
		{/if}

		<div class="plans">
			{#each plans?.plans || [] as plan (plan.id)}
				<button
					class="plan"
					class:active={selected === plan.id}
					onclick={() => (selected = plan.id)}
				>
					<span class="plan-name">{plan.name}</span>
					<span class="price">{pricePrefix(plan)}{plan.price_per_seat_month}<span class="per">/seat/mo</span></span>
					<ul>
						{#each plan.features as f}
							<li>{f}</li>
						{/each}
					</ul>
				</button>
			{/each}
		</div>

		<label class="label" for="seats">Seats (min 5)</label>
		<input id="seats" class="input" type="number" min="5" max="500" bind:value={seats} />

		<div class="actions">
			<button class="btn btn-primary" disabled={busy || !plans?.stripe_configured} onclick={checkout}>
				{busy ? 'Redirecting...' : 'Checkout with Stripe'}
			</button>
			<button class="btn" disabled={busy || !plans?.stripe_configured} onclick={openPortal}>
				Customer portal
			</button>
		</div>
	{/if}
</div>

<style>
	.crumb {
		font-size: 13px;
		color: var(--text-faint);
		margin-bottom: 8px;
	}

	.narrow {
		max-width: 820px;
	}

	.notice {
		padding: 12px 14px;
		border: 1px solid var(--border);
		border-radius: var(--radius-sm);
		background: var(--bg-elevated);
		font-size: 14px;
		margin: 12px 0 20px;
	}

	.plans {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 12px;
		margin: 20px 0;
	}

	.plan {
		text-align: left;
		padding: 18px;
		border: 1px solid var(--border);
		border-radius: var(--radius-sm);
		background: var(--bg-elevated);
		cursor: pointer;
		color: inherit;
	}

	.plan.active {
		border-color: var(--up);
		box-shadow: 0 0 0 1px var(--up);
	}

	.plan-name {
		font-weight: 700;
		display: block;
		margin-bottom: 6px;
	}

	.price {
		font-size: 1.4rem;
		font-weight: 750;
	}

	.per {
		font-size: 0.85rem;
		font-weight: 500;
		color: var(--text-dim);
	}

	.plan ul {
		margin: 12px 0 0;
		padding-left: 18px;
		font-size: 13.5px;
		color: var(--text-dim);
	}

	.label {
		display: block;
		margin-bottom: 6px;
		font-size: 13px;
		font-weight: 600;
	}

	.actions {
		display: flex;
		gap: 10px;
		margin-top: 16px;
		flex-wrap: wrap;
	}

	@media (max-width: 700px) {
		.plans {
			grid-template-columns: 1fr;
		}
	}
</style>
