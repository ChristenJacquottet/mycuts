import { createRoot } from "react-dom/client";
import "./base.css";
import Furniture from "./Furniture";
import { movedExplorerLink } from "./site";

const moved = movedExplorerLink(location.hash);
if (moved) location.replace(moved);
else createRoot(document.getElementById("root") as HTMLElement).render(<Furniture />);
