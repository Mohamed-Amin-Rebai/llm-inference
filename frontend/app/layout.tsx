import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "LLM Inference Lab",
  description: "A local and Kubernetes-native LLM chat workspace"
};

export default function RootLayout({
  children
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
