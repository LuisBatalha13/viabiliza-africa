import type { Metadata } from "next";

import { AccountSubscriptionPage } from "@/features/subscription/components/account-subscription-page";

export const metadata: Metadata = {
  title: "Minha assinatura | ViabilizA+ África",
};

export default function SubscriptionAccountPage() {
  return (
    <div className="va-themed-shell pricing-font-scope min-h-screen font-sans">
      <AccountSubscriptionPage />
    </div>
  );
}
