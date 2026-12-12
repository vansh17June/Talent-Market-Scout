import "./style.css";

export const metadata = {
  title: "Talent Market Scout",
  description: "Research hiring markets, pay and skills.",
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
