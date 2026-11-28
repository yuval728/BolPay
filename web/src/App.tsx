import { ElderPage } from "./pages/ElderPage";
import { FamilyPage } from "./pages/FamilyPage";

export function App() {
  const path = window.location.pathname;
  if (path.startsWith("/family")) {
    return <FamilyPage />;
  }
  return <ElderPage />;
}
