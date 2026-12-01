<script>
	import { goto } from '$app/navigation';
	import { onMount } from 'svelte';

	onMount(() => {
		goto('/admin/orgs', { replaceState: true });
	});
</script>

<p class="faint">Opening tenants…</p>
