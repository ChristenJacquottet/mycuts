const logos: Record<string, { file: string; width: number }> = {
  "Home Depot": { file: "home-depot.svg", width: 34 },
  "Lowe’s": { file: "lowes.svg", width: 72 },
  Menards: { file: "menards.svg", width: 108 },
  Thumbtack: { file: "thumbtack.svg", width: 120 },
};

// The surrounding control supplies the accessible name.
export default function Supplier({ name }: { name: string }) {
  const logo = logos[name];
  if (!logo) return null;

  return (
    <img
      src={`./suppliers/${logo.file}`}
      alt=""
      width={logo.width}
      height={34}
      style={{ display: "block", maxWidth: "100%", objectFit: "contain" }}
    />
  );
}
