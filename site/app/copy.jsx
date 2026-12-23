"use client";
import { useState } from "react";

export function Copy({ text }) {
	const [label, setLabel] = useState("copy");
	async function copy() {
		try {
			await navigator.clipboard.writeText(text);
			setLabel("copied");
		} catch {
			setLabel("select it instead");
		}
		setTimeout(() => setLabel("copy"), 2000);
	}
	return (
		<button type="button" onClick={copy} aria-live="polite">
			{label}
		</button>
	);
}
