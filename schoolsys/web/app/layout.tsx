import "./globals.css";
import { school } from "../config/school";

export const metadata = { title: { default: "Shule Connect", template: `%s | ${school.name}` }, description: "A trusted school portal connecting learners, parents and teachers." };
export const viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
