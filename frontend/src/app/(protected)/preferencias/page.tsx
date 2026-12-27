import { PreferencesWorkspace } from "@/features/preferences/components/preferences-workspace";
import { PrivacyDsarPanel } from "@/features/preferences/components/privacy-dsar-panel";

export default function PreferenciasPage() {
  return (
    <div className="space-y-6 pb-10">
      <PreferencesWorkspace />
      <PrivacyDsarPanel />
    </div>
  );
}
