import type { Metadata } from "next";

import { CheckoutPageClient } from "@/features/subscription/components/checkout-page";

export const metadata: Metadata = {
  title: "Checkout | ViabilizA+ África",
  description: "Finalizar pagamento da assinatura",
};

export default function CheckoutPage() {
  return (
    <div className="pricing-font-scope min-h-screen font-sans">
      <CheckoutPageClient />
    </div>
  );
}
