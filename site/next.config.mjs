import path from "node:path";

export default {
	output: "export",
	// The page reads ../bench/results.json.
	turbopack: { root: path.join(import.meta.dirname, "..") },
};
