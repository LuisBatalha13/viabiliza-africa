"use client";

import { useI18n } from "@/components/providers/locale-provider";
import { LegalDocumentPage } from "@/features/legal/components/legal-document-page";
import { DataProtection30CountriesSection } from "@/features/legal/components/data-protection-30-countries-section";
import { PRIVACY_EN, PRIVACY_PT, type LegalDocument } from "@/features/legal/legal-content";
import type { AppLocale } from "@/i18n";

const PRIVACY_FR: LegalDocument = {
  title: "Politique de confidentialité",
  subtitle: "Comment nous traitons vos données personnelles sur ViabilizA+ Africa",
  version: "2026-01",
  lastUpdated: "Janvier 2026",
  sections: [
    {
      title: "1. Responsable du traitement",
      paragraphs: [
        "ViabilizA+ Africa agit en qualité de responsable du traitement des données personnelles collectées via la Plateforme.",
        "Contact pour la confidentialité : comercial@viabiliza.africa",
      ],
    },
    {
      title: "2. Données collectées",
      paragraphs: [
        "Données de compte : nom, e-mail, profil d'accès, préférences (ex. : devise), identifiants d'authentification (y compris Google le cas échéant).",
        "Données d'utilisation : journaux d'accès, actions sur la Plateforme, notifications, messages de discussion et métadonnées de projets.",
        "Données de projet : informations commerciales et financières et documents importés volontairement dans les études de faisabilité.",
        "Données de paiement : traitées par des partenaires de paiement ; nous ne stockons pas les numéros complets de carte.",
      ],
    },
    {
      title: "3. Finalités",
      paragraphs: [
        "Fournir, maintenir et améliorer la Plateforme ; authentifier les utilisateurs ; appliquer les plans et limites contractuelles.",
        "Permettre la collaboration, le partage de projets, la génération de rapports et les communications opérationnelles.",
        "Respecter les obligations légales, prévenir la fraude et assurer la sécurité de l'information.",
      ],
    },
    {
      title: "4. Base légale",
      paragraphs: [
        "Exécution du contrat (prestation du service), consentement (ex. : inscription et conditions), intérêt légitime (sécurité, amélioration du produit) et obligations légales.",
      ],
    },
    {
      title: "5. Partage des données",
      paragraphs: [
        "Les données peuvent être partagées avec des collaborateurs autorisés dans le cadre de projets partagés.",
        "Nous recourons à des prestataires d'infrastructure (hébergement/base de données, e-mail, authentification Google, paiements) soumis à des engagements de protection adéquats.",
        "Nous ne vendons pas vos données personnelles à des tiers.",
      ],
    },
    {
      title: "6. Conservation",
      paragraphs: [
        "Nous conservons les données tant que le compte est actif et pendant la durée nécessaire aux fins légales, comptables ou de règlement des litiges.",
        "Vous pouvez demander la suppression sous réserve des limites légales et des obligations de piste d'audit.",
      ],
    },
    {
      title: "7. Sécurité",
      paragraphs: [
        "Nous appliquons des mesures techniques et organisationnelles raisonnables : contrôle d'accès par rôle, journalisation, chiffrement (HTTPS) et ségrégation des environnements.",
        "Aucun système n'est sûr à 100 % ; signalez tout incident suspect au contact ci-dessus.",
      ],
    },
    {
      title: "8. Vos droits",
      paragraphs: [
        "Vous pouvez demander l'accès, la rectification, l'effacement, la limitation ou l'opposition au traitement conformément au droit applicable.",
        "Contactez comercial@viabiliza.africa pour exercer vos droits. Nous répondrons dans les délais légaux.",
      ],
    },
    {
      title: "9. Cookies et stockage local",
      paragraphs: [
        "Nous utilisons des cookies et le stockage local essentiels pour la session, les préférences de langue/devise et la sécurité.",
        "Vous pouvez gérer les cookies dans votre navigateur ; leur désactivation peut affecter certaines fonctionnalités.",
      ],
    },
    {
      title: "10. Modifications",
      paragraphs: [
        "Cette politique peut être mise à jour. La version en vigueur porte la référence 2026-01 et est publiée sur cette page.",
      ],
    },
  ],
};

const PRIVACY_BY_LOCALE: Record<AppLocale, LegalDocument> = {
  pt: PRIVACY_PT,
  en: PRIVACY_EN,
  fr: PRIVACY_FR,
};

export default function PrivacidadePage() {
  const { locale } = useI18n();
  const document = PRIVACY_BY_LOCALE[locale] ?? PRIVACY_PT;
  return (
    <>
      <LegalDocumentPage document={document} kind="privacy" />
      <DataProtection30CountriesSection />
    </>
  );
}
