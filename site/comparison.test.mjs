import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

test("each exported metric names both programs and the direction of the ratio", () => {
	const html = readFileSync("out/index.html", "utf8");
	const bars = html.match(/<ul class="bars">(.*?)<\/ul>/s);
	assert.ok(bars, "missing benchmark chart");
	const rows = bars[1].match(/<li>.*?<\/li>/gs) ?? [];
	assert.equal(rows.length, 6);
	for (const row of rows) {
		const text = row.replace(/<[^>]+>/g, " ");
		assert.match(text, /omb: \d.*oh-my-pi: \d/);
		assert.match(text, /oh-my-pi divided by omb:\s*\d+×/);
	}
});
