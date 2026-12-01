<script>
	import { post } from '$lib/api.js';

	let name = $state('');
	let email = $state('');
	let company = $state('');
	let teamSize = $state('21-50');
	let message = $state('');
	let website = $state('');
	let busy = $state(false);
	let done = $state(false);
	let error = $state('');

	async function submit(event) {
		event.preventDefault();
		error = '';
		busy = true;
		try {
			await post('/contact', {
				name: name.trim(),
				email: email.trim(),
				company: company.trim(),
				team_size: teamSize,
				message: message.trim(),
				website
			});
			done = true;
		} catch (err) {
			if (err.status === 422) error = 'Check the fields and try again.';
			else error = err.message || 'Could not send your message.';
		} finally {
			busy = false;
		}
	}
</script>

{#if done}
	<div class="success" role="status">
		<p class="success-title">Message received.</p>
		<p class="muted">
			We’ll reply to <strong>{email}</strong>. Design-partner notes usually get a response within two
			business days.
		</p>
	</div>
{:else}
	<form class="form" onsubmit={submit}>
		<div class="hp" aria-hidden="true">
			<label for="website">Website</label>
			<input id="website" class="input" tabindex="-1" autocomplete="off" bind:value={website} />
		</div>

		<div class="grid">
			<div>
				<label class="label" for="contact-name">Name</label>
				<input id="contact-name" class="input" name="name" autocomplete="name" required bind:value={name} />
			</div>
			<div>
				<label class="label" for="contact-email">Work email</label>
				<input
					id="contact-email"
					class="input"
					type="email"
					name="email"
					autocomplete="email"
					required
					bind:value={email}
				/>
			</div>
			<div>
				<label class="label" for="contact-company">Company</label>
				<input
					id="contact-company"
					class="input"
					name="organization"
					autocomplete="organization"
					required
					bind:value={company}
				/>
			</div>
			<div>
				<label class="label" for="contact-size">Team size</label>
				<select id="contact-size" class="input" bind:value={teamSize}>
					<option value="5-20">5–20 people</option>
					<option value="21-50">21–50 people</option>
					<option value="51-200">51–200 people</option>
					<option value="200+">200+ people</option>
				</select>
			</div>
		</div>

		<label class="label" for="contact-message">What should we know?</label>
		<textarea
			id="contact-message"
			class="input"
			name="message"
			required
			minlength="10"
			placeholder="The team, the skills that are slipping, and what you want a pilot to prove."
			bind:value={message}
		></textarea>

		{#if error}<p class="error">{error}</p>{/if}

		<button class="btn btn-primary" type="submit" disabled={busy}>
			{busy ? 'Sending...' : 'Send message'}
		</button>
	</form>
{/if}

<style>
	.form,
	.success {
		display: flex;
		flex-direction: column;
		gap: 12px;
	}

	.grid {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 12px 14px;
	}

	.label {
		margin-top: 2px;
	}

	.error {
		margin: 0;
		color: var(--danger);
		font-size: 14px;
	}

	.success {
		padding: 8px 0 4px;
	}

	.success-title {
		margin: 0;
		font-family: var(--font-display);
		font-weight: 700;
		font-size: 1.25rem;
		letter-spacing: -0.03em;
	}

	.success .muted {
		margin: 0;
	}

	.success strong {
		color: var(--text);
		font-weight: 650;
	}

	.hp {
		position: absolute;
		left: -10000px;
		width: 1px;
		height: 1px;
		overflow: hidden;
	}

	@media (max-width: 640px) {
		.grid {
			grid-template-columns: 1fr;
		}
	}
</style>
