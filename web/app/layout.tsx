import type { Metadata } from "next";
import { Atkinson_Hyperlegible_Next, League_Gothic } from "next/font/google";
import "./globals.css";

const text = Atkinson_Hyperlegible_Next({ variable: "--font-text", subsets: ["latin"] });
const tall = League_Gothic({ variable: "--font-tall", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "The 67th Patient",
  description: "66 patients match. If a 67th shows up, the answer is blocked. A clinical data pipeline that tests itself in every run.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${text.variable} ${tall.variable} antialiased`}>
      <body>{children}</body>
    </html>
  );
}
