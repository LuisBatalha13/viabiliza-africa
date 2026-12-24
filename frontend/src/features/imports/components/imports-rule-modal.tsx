"use client";

import { useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Select } from "@/components/ui/select";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import { importsApi } from "@/lib/api/imports-api";
import type { ImportDashboardResponse } from "@/lib/types/imports";

interface ImportsRuleModalProps {
  open: boolean;
  onClose: () => void;
  locale: string;
  dashboard: ImportDashboardResponse | null;
  catName: (c: { category_code?: string; code?: string; name_pt: string; name_en?: string }) => string;
  onCreated: () => Promise<void>;
}

export function ImportsRuleModal({
  open,
  onClose,
  locale,
  dashboard,
  catName,
  onCreated,
}: ImportsRuleModalProps) {
  const [ruleType, setRuleType] = useState<"high_imi" | "yoy_surge" | "origin_concentration" | "agro_industrial_gap">("high_imi");
  const [ruleCategory, setRuleCategory] = useState("");
  const [ruleProvince, setRuleProvince] = useState("");
  const [ruleThreshold, setRuleThreshold] = useState("70");
  const [savingRule, setSavingRule] = useState(false);

  async function handleCreateRule(e: React.FormEvent) {
    e.preventDefault();
    setSavingRule(true);
    try {
      await importsApi.createAlertRule({
        rule_type: ruleType,
        category_code: ruleCategory || null,
        province: ruleProvince || null,
        threshold_value: ruleThreshold || "70",
        notify_in_app: true,
      });
      toast.success(
        tri(
          locale,
          "Regra de alerta subscrita com sucesso! Receberá notificações in-app.",
          "Alert rule subscribed successfully! You will receive in-app notifications.",
          "Règle d'alerte souscrite avec succès ! Vous recevrez des notifications in-app.",
        ),
      );
      onClose();
      await onCreated();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao criar regra", "Error creating rule", "Erreur lors de la création de la règle"),
      );
    } finally {
      setSavingRule(false);
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={tri(
        locale,
        "Subscrever Nova Regra de Alerta de Importação",
        "Subscribe New Import Alert Rule",
        "Souscrire une Nouvelle Règle d'Alerte",
      )}
    >
      <form onSubmit={(e) => void handleCreateRule(e)} className="space-y-4">
        <Select
          label={tri(locale, "Gatilho do Alerta", "Alert Trigger", "Déclencheur d'Alerte")}
          value={ruleType}
          onChange={(e) =>
            setRuleType(
              e.target.value as "high_imi" | "yoy_surge" | "origin_concentration" | "agro_industrial_gap",
            )
          }
        >
          <option value="high_imi">
            {tri(
              locale,
              "Lacuna de Substituição Elevada (IMI ≥ limiar %)",
              "High Substitution Gap (IMI ≥ threshold %)",
              "Déficit de Substitution Élevé (IMI ≥ seuil %)",
            )}
          </option>
          <option value="yoy_surge">
            {tri(
              locale,
              "Aceleração de Importações (YoY ≥ limiar %)",
              "Import Surge (YoY ≥ threshold %)",
              "Accélération des Importations (YoY ≥ seuil %)",
            )}
          </option>
          <option value="agro_industrial_gap">
            {tri(
              locale,
              "Ponto Cego Agro-Indústria (Score ≥ limiar)",
              "Agro-Industrial Blind Spot (Score ≥ threshold)",
              "Angle Mort Agro-Industriel (Score ≥ seuil)",
            )}
          </option>
          <option value="origin_concentration">
            {tri(
              locale,
              "Concentração num Único País (> limiar %)",
              "Single-Country Concentration (> threshold %)",
              "Concentration sur un Seul Pays (> seuil %)",
            )}
          </option>
        </Select>
        <Select
          label={tri(
            locale,
            "Categoria INE (opcional — todas se vazio)",
            "INE Category (optional — all if empty)",
            "Catégorie INE (optionnel — toutes si vide)",
          )}
          value={ruleCategory}
          onChange={(e) => setRuleCategory(e.target.value)}
        >
          <option value="">{tri(locale, "Todas as categorias INE", "All INE categories", "Toutes les catégories INE")}</option>
          {(dashboard?.category_catalog ?? []).map((c) => (
            <option key={c.code} value={c.code}>
              {catName(c)}
            </option>
          ))}
        </Select>
        {ruleType === "agro_industrial_gap" ? (
          <Input
            label={tri(locale, "Província alvo (opcional)", "Target province (optional)", "Province cible (optionnel)")}
            placeholder="Ex: moxico, huambo, benguela"
            value={ruleProvince}
            onChange={(e) => setRuleProvince(e.target.value)}
          />
        ) : null}
        <Input
          label={tri(locale, "Limiar de Disparo (% ou Score)", "Trigger Threshold (% or Score)", "Seuil de Déclenchement (% ou Score)")}
          type="number"
          value={ruleThreshold}
          onChange={(e) => setRuleThreshold(e.target.value)}
          required
        />
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="outline" onClick={onClose}>
            {tri(locale, "Cancelar", "Cancel", "Annuler")}
          </Button>
          <Button type="submit" loading={savingRule}>
            {tri(locale, "Guardar Regra & Subscrever", "Save Rule & Subscribe", "Enregistrer & S'abonner")}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
