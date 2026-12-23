import { Anton, IBM_Plex_Mono } from "next/font/google";
import "./globals.css";

const mono = IBM_Plex_Mono({ weight: ["400", "600"], subsets: ["latin"], variable: "--mono" });
const wide = Anton({ weight: "400", subsets: ["latin"], variable: "--wide" });

const title = "Oh My Blood: a minimal coding agent for your terminal";
const description =
	"omb is a small, fast coding agent for the terminal, written in Blood. One file, a quick start and little memory. Use your ChatGPT, Grok or Claude plan, or an API key.";

export const metadata = {
	metadataBase: new URL("https://www.ohmyblood.com"),
	title,
	description,
	alternates: { canonical: "/" },
	openGraph: { title, description, url: "/", siteName: "Oh My Blood", type: "website" },
	twitter: { card: "summary_large_image" },
};

export const viewport = { themeColor: "#090909", colorScheme: "dark" };

export default function Layout({ children }) {
	return (
		<html lang="en" className={`${mono.variable} ${wide.variable}`}>
			<body>{children}</body>
		</html>
	);
}
