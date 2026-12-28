import type { Metadata } from "next";
import { Big_Shoulders, Sofia_Sans, Sofia_Sans_Extra_Condensed } from "next/font/google";
import "./globals.css";

const tall = Big_Shoulders({ variable: "--font-tall-face", subsets: ["latin"] });
const text = Sofia_Sans({ variable: "--font-text-face", subsets: ["latin"] });
const print = Sofia_Sans_Extra_Condensed({ variable: "--font-print-face", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "The 67th Patient",
  description: "66 patients match. If a 67th shows up, the answer is blocked. A clinical data pipeline that tests itself in every run.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${tall.variable} ${text.variable} ${print.variable} antialiased`}>
      <body>{children}</body>
    </html>
  );
}
