import { readFileSync } from "node:fs";
import results from "../../bench/results.json";
import { Copy } from "./copy";

const REPO = "https://github.com/G-man3207/oh-my-blood";
const [, INSTALL] = readFileSync("../README.md", "utf8").match(/## Install\s+```sh\n([\s\S]*?)\n```/);

const seconds = ms => (ms < 100 ? `${ms.toFixed(ms < 10 ? 1 : 0)} ms` : `${(ms / 1000).toFixed(2)} s`);
const megabytes = mb => `${mb.toFixed(mb < 10 ? 1 : 0)} MB`;
const METRICS = /** @type {const} */ ([
	["program_mb", "program size", "one file, installed", megabytes],
	["prompt_ms", "start", "launch to first prompt sent", seconds],
	["memory_mb", "memory", "open and idle", megabytes],
	["stream_cpu_percent", "processor", "one core, while text streams in", percent => `${percent.toFixed(0)}%`],
	["tool_step_ms", "per tool call", "the harness's own time", seconds],
	["request_tokens", "instructions", "sent with every new session", tokens => `${(tokens / 1000).toFixed(1)}k tokens`],
]);

const about = {
	"@context": "https://schema.org",
	"@type": "SoftwareApplication",
	name: "Oh My Blood",
	alternateName: "omb",
	applicationCategory: "DeveloperApplication",
	operatingSystem: "Linux, macOS 15+ on Apple Silicon",
	url: "https://www.ohmyblood.com",
	sameAs: REPO,
	license: `${REPO}/blob/main/LICENSE`,
	offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
};

function Out({ href, children }) {
	return (
		<a href={href}>
			{children} <span aria-hidden="true">↗</span>
		</a>
	);
}

function Section({ title, intro, children }) {
	return (
		<section>
			<div className="rail">
				<h2>{title}</h2>
				<p>{intro}</p>
			</div>
			<div>{children}</div>
		</section>
	);
}

export default function Page() {
	const { omb, omp, runs } = results;
	return (
		<main>
			<script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(about) }} />
			<header>
				<h1>
					<svg viewBox="5.5 1.5 21 29.5" aria-hidden="true">
						<path d="M16 1.5C20 9 26.5 14.5 26.5 20.5a10.5 10.5 0 0 1-21 0C5.5 14.5 12 9 16 1.5Z" />
					</svg>
					oh my blood
				</h1>
				<p>
					a <mark>minimal</mark> coding agent for your terminal.
					<br />
					<mark>one small file</mark> that starts in {seconds(omb.prompt_ms)} and uses {megabytes(omb.memory_mb)} of memory.
					<br />
					written from scratch in <a href="https://blood-lang.org">Blood</a>. the command is <b>omb</b>.
				</p>
				<p className="soft">
					<em>early pre-alpha.</em> it runs commands and edits files without asking first, and Blood&apos;s cryptography is
					unaudited.
				</p>
				<div className="command">
					<code>{INSTALL}</code>
					<Copy text={INSTALL} />
				</div>
				<p className="links">
					<Out href={REPO}>GitHub</Out>
					<Out href={`${REPO}/releases/latest`}>latest release</Out>
					<span className="soft">Linux and macOS 15+ on Apple Silicon</span>
				</p>
			</header>

			<Section title="what it looks like" intro="a real session, shortened. it read two files, changed one line and ran the tests.">
				<pre className="screen" tabIndex={0}>
					<b>› the tests fail. fix slug.py, keep it short</b>
					{"\n\n"}
					<i>  glob</i>  *  2 lines{"\n"}
					<i>  read</i>  slug.py  3 lines{"\n"}
					<i>  read</i>  test_slug.py  8 lines{"\n"}
					<i>  edit</i>  slug.py  +1 -1{"\n"}
					{"     def slug(title):\n"}
					<del>{'    -    return title.lower().replace(" ", "-")'}</del>
					{"\n"}
					<ins>{'    +    return "-".join(title.lower().split())'}</ins>
					{"\n"}
					<i>  bash</i>  python -m pytest -q 2&gt;&amp;1 | tail -3  2 lines{"\n\n"}
					<b>
						{'  slug.py:2 now uses "-".join(title.lower().split()), which strips ends and\n'}
						{"  collapses runs of whitespace. Both tests pass."}
					</b>
				</pre>
			</Section>

			<Section
				title="really small"
				intro="measured against oh-my-pi, the agent it was rewritten from. oh-my-pi does far more, and part of the difference is the price of that."
			>
				<p className="legend">
					<span className="red">omb {omb.version}</span> <span className="soft">oh-my-pi {omp.version}</span>
					<small>ratio: oh-my-pi ÷ omb</small>
				</p>
				<ul className="bars">
					{METRICS.map(([key, name, what, format]) => (
						<li key={key}>
							<div>
								{name}
								<small>{what}</small>
							</div>
							<div>
								<span className="bar" style={{ "--share": omb[key] / omp[key] }}>
									{`omb: ${format(omb[key])}`}
								</span>
								<span className="bar other" style={{ "--share": 1 }}>
									{`oh-my-pi: ${format(omp[key])}`}
								</span>
							</div>
							<mark>
								<span className="sr-only">oh-my-pi divided by omb: </span>
								{`${Math.round(omp[key] / omb[key])}×`}
							</mark>
						</li>
					))}
				</ul>
				<p className="soft">
					medians of up to {runs} runs, same machine, same fake model server. <Out href={`${REPO}/tree/main/bench`}>run it yourself</Out>
				</p>
			</Section>

			<Section title="your model" intro="sign in with a plan you already pay for, or bring a key.">
				<dl>
					<dt>omb login openai-codex</dt>
					<dd>ChatGPT, in the browser</dd>
					<dt>omb login xai-oauth</dt>
					<dd>Grok, in the browser</dd>
					<dt>omb login xai</dt>
					<dd>Grok, with an API key</dd>
					<dt>omb login claude-agent</dt>
					<dd>Claude, through your own Claude Code</dd>
					<dt>omb login anthropic</dt>
					<dd>an API key; also openai, zai</dd>
					<dt>omb</dt>
					<dd>start in this folder</dd>
				</dl>
				<p className="soft">any server that speaks the OpenAI or Anthropic API works too, including one on your own machine.</p>
			</Section>

			<Section title="what it can do" intro="fourteen tools, and no more than that. what isn't there can't slow you down.">
				<ul className="can">
					<li>read, write, edit and search files</li>
					<li>run commands, also in the background</li>
					<li>run Python and JavaScript that keep their state</li>
					<li>drive a headless Chrome</li>
					<li>search the web and fetch pages</li>
					<li>hand work to subagents</li>
					<li>message your other omb agents</li>
					<li>follow your AGENTS.md and skills</li>
					<li>update itself, if you want it to</li>
				</ul>
			</Section>

			<footer className="soft">
				free and open source, MIT licensed. started as a fork of <a href="https://github.com/can1357/oh-my-pi">oh-my-pi</a>. an
				independent project, not made by the Blood team.
			</footer>
		</main>
	);
}
