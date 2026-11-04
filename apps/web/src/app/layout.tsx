import type { Metadata } from "next";
import "./globals.css";
import { Bricolage_Grotesque, Instrument_Sans } from "next/font/google";
import { cn } from "@/lib/utils";

const bricolage = Bricolage_Grotesque({
  subsets: ["latin"],
  variable: "--font-bricolage",
  display: "swap",
});

const instrument = Instrument_Sans({
  subsets: ["latin"],
  variable: "--font-instrument",
  display: "swap",
});

export const metadata: Metadata = {
  title: "SignBridge — sign to speech",
  description:
    "A real-time sign language demo that turns six signs into spoken sentences.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={cn(bricolage.variable, instrument.variable)}>
      <body>{children}</body>
    </html>
  );
}
