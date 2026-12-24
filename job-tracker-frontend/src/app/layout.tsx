import "./globals.css";

export const metadata = {
  title: "Job Tracker",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-zinc-100 text-zinc-900 antialiased">{children}</body>
    </html>
  );
}
