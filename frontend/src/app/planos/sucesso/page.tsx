import type { Metadata } from "next";

import { PaymentSuccessPage } from "@/features/subscription/components/payment-success-page";

export const metadata: Metadata = {
  title: "Pagamento confirmado | ViabilizA+ África",
};

export default function SuccessPage() {
  return (
    <div className="pricing-font-scope min-h-screen font-sans">
      <PaymentSuccessPage />
    </div>
  );
}
