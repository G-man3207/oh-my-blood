import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const css = readFileSync("app/globals.css", "utf8");
const linkStyle = css.match(/^a\s*\{([^}]*)\}/m)?.[1];

test("links are underlined without hover", () => {
	assert.ok(linkStyle, "missing default link style");
	assert.match(linkStyle, /text-decoration:\s*underline\b/);
});

function luminance(name) {
	const [, hex] = css.match(new RegExp(`--${name}:\\s*#([0-9a-f]{6})`, "i"));
	const [r, g, b] = Array.from(Buffer.from(hex, "hex"), byte => {
		const c = byte / 255;
		return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
	});
	return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

test("inline links contrast at least 3:1 with surrounding text", () => {
	const html = readFileSync("out/index.html", "utf8");
	const blocks = [...html.matchAll(/<(p|footer)\b([^>]*)>(.*?)<\/\1>/gs)].filter(match => match[3].includes("<a "));
	assert.ok(blocks.length, "missing inline links");
	const [, color] = linkStyle.match(/color:\s*var\(--([\w-]+)\)/);
	const link = luminance(color);
	for (const [, , attrs, copy] of blocks) {
		const text = luminance(/\bsoft\b/.test(attrs) ? "soft" : "text");
		const ratio = (Math.max(link, text) + 0.05) / (Math.min(link, text) + 0.05);
		assert.ok(ratio >= 3, `${ratio.toFixed(2)}:1 in ${copy}`);
	}
});

test("benchmark bars match the legend and contrast at least 3:1 with the page", () => {
	const html = readFileSync("out/index.html", "utf8");
	const legend = html.match(/<p class="legend">(.*?)<\/p>/s)?.[1];
	assert.ok(legend, "missing benchmark legend");
	assert.match(css, /\.legend span::before\s*\{[^}]*background:\s*currentColor\b/);
	for (const [program, selector] of [["omb", "bar"], ["oh-my-pi", "other"]]) {
		const bar = css.match(new RegExp(`\\.${selector}::before\\s*\\{([^}]*)\\}`))?.[1];
		const color = bar?.match(/background:\s*var\(--([\w-]+)\)/)?.[1];
		assert.ok(color, `${program} bar must use a palette color`);
		const swatch = legend.match(new RegExp(`<span class="([\\w-]+)">${program}\\b`))?.[1];
		assert.ok(swatch, `missing ${program} swatch`);
		const style = css.match(new RegExp(`\\.${swatch}\\b[^{]*\\{([^}]*)\\}`))?.[1];
		assert.equal(style?.match(/color:\s*var\(--([\w-]+)\)/)?.[1], color, `${program} legend color`);
		const ratio = (luminance(color) + 0.05) / (luminance("back") + 0.05);
		assert.ok(ratio >= 3, `${program} bar: ${ratio.toFixed(2)}:1`);
	}
});
