"use client";

import { useI18n } from "@/components/providers/locale-provider";
import { LegalDocumentPage } from "@/features/legal/components/legal-document-page";
import { TERMS_EN, TERMS_PT, type LegalDocument } from "@/features/legal/legal-content";
import type { AppLocale } from "@/i18n";

const TERMS_FR: LegalDocument = {
  title: "Conditions d'utilisation",
  subtitle: "ViabilizA+ Africa — plateforme d'études de faisabilité économique et financière",
  version: "2026-01",
  lastUpdated: "Janvier 2026",
  sections: [
    {
      title: "1. Acceptation",
      paragraphs: [
        "En créant un compte ou en utilisant ViabilizA+ Africa (la « Plateforme »), vous confirmez avoir lu, compris et accepté les présentes Conditions d'utilisation ainsi que la Politique de confidentialité.",
        "Si vous n'êtes pas d'accord, veuillez ne pas utiliser la Plateforme.",
      ],
    },
    {
      title: "2. Service",
      paragraphs: [
        "La Plateforme met à disposition des outils de création de projets, d'ingestion de données, d'analyse financière, de simulation, de génération de rapports et de collaboration d'équipe.",
        "Les résultats produits constituent une aide à la décision et ne remplacent pas un avis juridique, fiscal ou d'audit indépendant.",
      ],
    },
    {
      title: "3. Comptes et accès",
      paragraphs: [
        "L'inscription peut être soumise à une invitation ou à une approbation administrative selon la politique de votre organisation.",
        "Vous êtes responsable de la confidentialité de vos identifiants et de toute activité réalisée sous votre compte.",
        "Les comptes inactifs ou en infraction avec ces conditions peuvent être suspendus ou clôturés.",
      ],
    },
    {
      title: "4. Plans et paiements",
      paragraphs: [
        "Les fonctionnalités, quotas de projets, collaborateurs et intégrations dépendent de votre abonnement actif.",
        "Les tarifs, cycles de facturation et conditions commerciales sont affichés sur la page des plans et confirmés lors du paiement.",
        "Le défaut de paiement peut entraîner une rétrogradation ou une restriction des fonctionnalités.",
      ],
    },
    {
      title: "5. Données et contenus de l'utilisateur",
      paragraphs: [
        "Vous conservez la propriété des données et documents que vous importez (projets, budgets, rapports, messages).",
        "Vous accordez à la Plateforme une licence limitée pour traiter ces contenus aux seules fins de fournir le service, y compris les sauvegardes et exportations demandées.",
        "Il est interdit d'importer des contenus illicites, diffamatoires ou portant atteinte aux droits de tiers.",
      ],
    },
    {
      title: "6. Utilisation acceptable",
      paragraphs: [
        "Il est interdit de tenter d'accéder sans autorisation aux données d'autres utilisateurs, de compromettre la sécurité de la Plateforme, de procéder à de l'ingénierie inverse ou d'utiliser le service à des fins frauduleuses.",
        "Le partage de projets doit respecter les accords de confidentialité applicables entre les parties.",
      ],
    },
    {
      title: "7. Propriété intellectuelle",
      paragraphs: [
        "La marque, l'interface, le logiciel et la documentation de la Plateforme appartiennent à ViabilizA+ Africa ou à ses concédants.",
        "Ces conditions ne vous transfèrent aucun droit de propriété, hormis le droit d'usage prévu par votre abonnement.",
      ],
    },
    {
      title: "8. Limitation de responsabilité",
      paragraphs: [
        "La Plateforme est fournie « en l'état », avec des efforts raisonnables de disponibilité et d'exactitude.",
        "Dans les limites autorisées par la loi applicable, nous déclinons toute responsabilité pour les pertes indirectes, manques à gagner ou décisions prises sur la seule base des sorties de la Plateforme.",
      ],
    },
    {
      title: "9. Modifications",
      paragraphs: [
        "Nous pouvons mettre à jour ces conditions. La version en vigueur est identifiée par son numéro de version (ex. : 2026-01) et communiquée lorsque pertinent.",
        "L'utilisation continue après modification vaut acceptation de la nouvelle version, sauf exigence légale de consentement explicite.",
      ],
    },
    {
      title: "10. Droit applicable et contact",
      paragraphs: [
        "Les présentes conditions sont régies par les lois de la République d'Angola, sans préjudice des règles impératives de protection des consommateurs applicables.",
        "Questions relatives à ces conditions : comercial@viabiliza.africa",
      ],
    },
  ],
};

const TERMS_BY_LOCALE: Record<AppLocale, LegalDocument> = {
  pt: TERMS_PT,
  en: TERMS_EN,
  fr: TERMS_FR,
};

export default function TermosPage() {
  const { locale } = useI18n();
  const document = TERMS_BY_LOCALE[locale] ?? TERMS_PT;
  return <LegalDocumentPage document={document} kind="terms" />;
}
