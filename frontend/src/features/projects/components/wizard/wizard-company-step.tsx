"use client";

import type { MutableRefObject, RefObject } from "react";
import type { UseFormReturn } from "react-hook-form";
import { CheckCircle2, FileUp, MapPin, Search } from "lucide-react";

import { AfricaInteractiveMap } from "@/components/geo/africa-interactive-map";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PhoneInput } from "@/components/ui/phone-input";
import { SearchableSelect, type SearchableSelectOption } from "@/components/ui/searchable-select";
import { Textarea } from "@/components/ui/textarea";
import { useI18n } from "@/components/providers/locale-provider";
import type { WizardValues } from "@/features/projects/components/wizard/wizard-schema";
import { tri } from "@/i18n/tri";
import type { AfricaCorridor, AfricaCountryHub, AfricaPort, GeoSiteTelemetry } from "@/lib/types/geo";

export function WizardCompanyStep({
  form,
  values: w,
  province,
  provinceOptions,
  municipalityOptions,
  loadingMunicipalities,
  lookingUpNif,
  lastSearchedNif,
  onLookupNif,
  extractingDoc,
  documentFileRef,
  onExtractDocument,
  geocoding,
  measuringTelemetry,
  onGeocode,
  geoInfo,
  onClearGeoInfo,
  geoCatalog,
  geoTelemetry,
  onMapPick,
}: {
  form: UseFormReturn<WizardValues>;
  values: Partial<WizardValues>;
  province?: string;
  provinceOptions: SearchableSelectOption[];
  municipalityOptions: SearchableSelectOption[];
  loadingMunicipalities: boolean;
  lookingUpNif: boolean;
  lastSearchedNif: MutableRefObject<string | null>;
  onLookupNif: (nif?: string) => void;
  extractingDoc: boolean;
  documentFileRef: RefObject<HTMLInputElement | null>;
  onExtractDocument: (file: File) => void;
  geocoding: boolean;
  measuringTelemetry: boolean;
  onGeocode: () => void;
  geoInfo: string | null;
  onClearGeoInfo: () => void;
  geoCatalog: {
    countries: Record<string, AfricaCountryHub>;
    corridors: AfricaCorridor[];
    ports: AfricaPort[];
  } | null;
  geoTelemetry: GeoSiteTelemetry | null;
  onMapPick: (lat: number, lng: number) => void;
}) {
  const { locale } = useI18n();
  const isAngola = (w.country || "AO").toUpperCase() === "AO";

  return (
    <section className="space-y-6">
      <header className="space-y-1">
        <h2 className="text-xl font-semibold text-zinc-900">
          {tri(locale, "Dados da empresa", "Company & Legal Profile", "Données de l'entreprise")}
        </h2>
        <p className="text-sm text-zinc-500">
          {isAngola
            ? tri(
                locale,
                "Consulta AGT, localização administrativa (província/município) e contactos oficiais.",
                "AGT tax lookup, administrative location (province/municipality), and official contacts.",
                "Consultation AGT, localisation administrative (province/municipalité) et contacts officiels.",
              )
            : tri(
                locale,
                `Registo fiscal, localização da sede (${w.country || "SADC"}) e contactos oficiais.`,
                `Tax registration, headquarters location (${w.country || "SADC"}), and corporate contacts.`,
                `Immatriculation fiscale, siège social (${w.country || "SADC"}) et contacts officiels.`,
              )}
        </p>
      </header>

      <div className="space-y-3 rounded-xl border border-emerald-100 bg-emerald-50/50 p-4">
        <div className="grid gap-4 md:grid-cols-[1fr_auto]">
          <div className="space-y-1">
            <Input
              label={
                isAngola
                  ? tri(locale, "NIF da empresa", "Company NIF (Tax ID)", "NIF de l'entreprise")
                  : tri(
                      locale,
                      `Identificador Fiscal / NUIT (${w.country || "SADC"})`,
                      `Company Tax ID / Reg. No. (${w.country || "SADC"})`,
                      `Identifiant Fiscal / RCCM (${w.country || "SADC"})`,
                    )
              }
              placeholder={isAngola ? "Ex: 5000450030" : "Ex: 400123456 / Reg. No."}
              value={w.company_tax_id || ""}
              onChange={(e) => {
                const raw = e.target.value;
                form.setValue("company_tax_id", raw, {
                  shouldDirty: true,
                  shouldValidate: true,
                });
                if (isAngola) {
                  const val = raw.replace(/\s+/g, "");
                  if (val.length === 10 && val !== lastSearchedNif.current) {
                    lastSearchedNif.current = val;
                    onLookupNif(val);
                  }
                }
              }}
              onBlur={(e) => {
                if (!isAngola) return;
                const val = (e.target.value ?? "").replace(/\s+/g, "");
                if (val.length >= 8 && val !== lastSearchedNif.current) {
                  lastSearchedNif.current = val;
                  onLookupNif(val);
                }
              }}
              onKeyDown={(e) => {
                if (e.key === "Enter" && isAngola) {
                  e.preventDefault();
                  const val = (form.getValues("company_tax_id") ?? "").replace(/\s+/g, "");
                  if (val) {
                    lastSearchedNif.current = val;
                    onLookupNif(val);
                  }
                }
              }}
            />
            <p className="text-xs text-zinc-500">
              {isAngola
                ? tri(
                    locale,
                    "A busca é automática ao digitar os 10 dígitos do NIF ou ao mudar de campo.",
                    "Auto-lookup triggers on 10-digit NIF entry or blur.",
                    "La recherche automatique se déclenche à la saisie des 10 chiffres du NIF.",
                  )
                : tri(
                    locale,
                    "Introduza o identificador fiscal ou matrícula comercial para os relatórios.",
                    "Enter company registration / Tax ID for reporting.",
                    "Entrez l'identifiant fiscal ou le numéro d'immatriculation pour les rapports.",
                  )}
            </p>
          </div>
          {isAngola ? (
            <div className="flex items-start md:items-end">
              <Button
                type="button"
                variant="outline"
                loading={lookingUpNif}
                onClick={() => {
                  const val = form.getValues("company_tax_id")?.trim();
                  lastSearchedNif.current = val || null;
                  onLookupNif(val);
                }}
              >
                <Search className="h-4 w-4" />
                {tri(locale, "Buscar na AGT", "AGT Lookup", "Rechercher AGT")}
              </Button>
            </div>
          ) : null}
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <Button
            type="button"
            variant="secondary"
            loading={extractingDoc}
            onClick={() => documentFileRef.current?.click()}
          >
            <FileUp className="h-4 w-4" />
            {tri(locale, "Importar documento (PDF)", "Import document (PDF)", "Importer un document (PDF)")}
          </Button>
          <p className="text-xs text-zinc-600">
            {tri(
              locale,
              "Carregue certidão ou alvará para preencher NIF, nome e contactos automaticamente.",
              "Upload incorporation certificate or license to auto-fill Tax ID, name and contacts.",
              "Téléversez les statuts ou la licence pour pré-remplir NIF, nom et contacts.",
            )}
          </p>
          <input
            ref={documentFileRef}
            type="file"
            accept=".pdf,.txt"
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) onExtractDocument(file);
              e.target.value = "";
            }}
          />
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="md:col-span-2">
          <Input
            label={tri(locale, "Nome da empresa *", "Company name *", "Nom de l'entreprise *")}
            {...form.register("company_name")}
            error={form.formState.errors.company_name?.message}
          />
        </div>
        {w.company_activity ? (
          <div className="rounded-lg bg-zinc-50 px-3 py-2 text-sm text-zinc-600 md:col-span-2">
            <span className="font-medium text-zinc-700">
              {tri(locale, "Actividade (AGT): ", "Activity (AGT): ", "Activité (AGT) : ")}
            </span>
            {w.company_activity}
          </div>
        ) : null}
        {isAngola ? (
          <>
            <SearchableSelect
              label={tri(locale, "Província *", "Province *", "Province *")}
              placeholder={tri(locale, "Seleccionar província...", "Select province...", "Sélectionner une province...")}
              searchPlaceholder={tri(locale, "Pesquisar província...", "Search province...", "Rechercher une province...")}
              value={w.company_province || ""}
              onChange={(value) => {
                form.setValue("company_province", value, { shouldValidate: true });
                form.setValue("company_municipality", "");
                form.setValue("bank_branch", "");
                form.setValue("geocode_verified", false);
                onClearGeoInfo();
              }}
              options={provinceOptions}
              error={form.formState.errors.company_province?.message}
            />
            <SearchableSelect
              label={tri(locale, "Município *", "Municipality *", "Municipalité *")}
              placeholder={
                loadingMunicipalities
                  ? tri(locale, "A carregar municípios...", "Loading municipalities...", "Chargement des municipalités...")
                  : province
                    ? tri(locale, "Seleccionar município...", "Select municipality...", "Sélectionner une municipalité...")
                    : tri(locale, "Seleccione primeiro a província", "Select province first", "Sélectionnez d'abord la province")
              }
              searchPlaceholder={tri(locale, "Pesquisar município...", "Search municipality...", "Rechercher une municipalité...")}
              value={w.company_municipality || ""}
              onChange={(value) => {
                form.setValue("company_municipality", value, { shouldValidate: true });
                form.setValue("geocode_verified", false);
                onClearGeoInfo();
              }}
              options={municipalityOptions}
              disabled={!province || loadingMunicipalities}
              error={form.formState.errors.company_municipality?.message}
            />
          </>
        ) : (
          <>
            <Input
              label={tri(locale, "Província / Estado *", "Province / State *", "Province / État *")}
              placeholder="Ex: Gauteng, Lagos, Nairobi, Maputo..."
              value={w.company_province || ""}
              onChange={(e) =>
                form.setValue("company_province", e.target.value, { shouldValidate: true })
              }
              error={form.formState.errors.company_province?.message}
            />
            <Input
              label={tri(locale, "Cidade / Município *", "City / Municipality *", "Ville / Commune *")}
              placeholder="Ex: Johannesburg, Victoria Island, Nairobi..."
              value={w.company_municipality || ""}
              onChange={(e) =>
                form.setValue("company_municipality", e.target.value, { shouldValidate: true })
              }
              error={form.formState.errors.company_municipality?.message}
            />
          </>
        )}
        <div className="md:col-span-2">
          <Textarea
            label={tri(locale, "Morada / endereço", "Address", "Adresse")}
            rows={2}
            placeholder={tri(locale, "Rua, bairro, número...", "Street, district, number...", "Rue, quartier, numéro...")}
            {...form.register("company_address")}
          />
        </div>
        <div className="flex flex-wrap items-center gap-3 md:col-span-2">
          <Button
            type="button"
            variant="outline"
            loading={geocoding || measuringTelemetry}
            onClick={onGeocode}
            disabled={
              isAngola
                ? !province || !w.company_municipality
                : !w.company_province && !w.company_municipality && !w.company_address
            }
          >
            <MapPin className="h-4 w-4" />
            {tri(
              locale,
              "Validar localização & Medir infraestruturas",
              "Validate location & Measure utilities",
              "Valider la localisation & Mesurer les infrastructures",
            )}
          </Button>
          {w.geocode_verified ? (
            <Badge className="gap-1 bg-emerald-100 text-emerald-800">
              <CheckCircle2 className="h-3.5 w-3.5" />
              {tri(locale, "Geocodificação confirmada", "Geocoding confirmed", "Géocodage confirmé")}
            </Badge>
          ) : null}
          {w.company_latitude && w.company_longitude ? (
            <span className="font-mono text-xs text-zinc-500">
              GPS: {Number(w.company_latitude).toFixed(4)}, {Number(w.company_longitude).toFixed(4)}
            </span>
          ) : null}
        </div>
        {geoInfo ? (
          <p className="text-xs text-emerald-700 md:col-span-2">{geoInfo}</p>
        ) : null}
        <div className="space-y-3 rounded-xl border border-zinc-200 bg-zinc-50/70 p-3.5 md:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="text-xs font-semibold text-zinc-800">
                {tri(
                  locale,
                  "Mapa Interactivo Pan-Africano (Clique no mapa para marcar o local exacto do projecto)",
                  "Interactive Pan-African Map (Click on the map to pin the exact project site)",
                  "Carte Interactive Panafricaine (Cliquez pour localiser précisément le site)",
                )}
              </p>
              <p className="text-[11px] text-zinc-500">
                {tri(
                  locale,
                  "Mede distâncias reais a mercados, portos, rede eléctrica, água, estradas e corredores logísticos em toda a África.",
                  "Measures real distances to markets, ports, power grid, water, roads and logistics corridors across Africa.",
                  "Mesure les distances réelles aux marchés, ports, réseau électrique, eau, routes et corridors en Afrique.",
                )}
              </p>
            </div>
          </div>
          <AfricaInteractiveMap
            heightClassName="h-[260px]"
            interactiveSelect
            center={(() => {
              const lat = Number(w.company_latitude);
              const lng = Number(w.company_longitude);
              if (Number.isFinite(lat) && Number.isFinite(lng) && (lat !== 0 || lng !== 0)) {
                return [lat, lng];
              }
              const hub = geoCatalog?.countries[(w.country || "AO").toUpperCase()];
              return hub?.center ?? [-8.8383, 13.2344];
            })()}
            zoom={(() => {
              const lat = Number(w.company_latitude);
              const lng = Number(w.company_longitude);
              if (Number.isFinite(lat) && Number.isFinite(lng) && (lat !== 0 || lng !== 0)) {
                return 12;
              }
              const hub = geoCatalog?.countries[(w.country || "AO").toUpperCase()];
              return hub?.zoom ?? 6;
            })()}
            selectedPoint={(() => {
              const lat = Number(w.company_latitude);
              const lng = Number(w.company_longitude);
              if (!Number.isFinite(lat) || !Number.isFinite(lng) || (lat === 0 && lng === 0)) {
                return null;
              }
              return { lat, lng, label: w.name || w.company_name || tri(locale, "Local do Projecto", "Project Site", "Site du Projet") };
            })()}
            corridors={geoCatalog?.corridors ?? []}
            ports={geoCatalog?.ports ?? []}
            onSelectPoint={onMapPick}
          />
          {geoTelemetry ? (
            <div className="grid gap-2 pt-1 sm:grid-cols-2 lg:grid-cols-3">
              <div className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs">
                <span className="text-zinc-500">{tri(locale, "Mercado principal:", "Main market:", "Marché principal :")}</span>
                <p className="font-semibold text-zinc-900">
                  {geoTelemetry.nearest_market} · {geoTelemetry.distance_to_market_km} km ({geoTelemetry.avg_transport_time_hours} h)
                </p>
              </div>
              <div className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs">
                <span className="text-zinc-500">{tri(locale, "Corredor logístico:", "Logistics corridor:", "Corridor logistique :")}</span>
                <p className="font-semibold text-zinc-900">
                  {tri(
                    locale,
                    geoTelemetry.nearest_corridor?.name_pt ?? "—",
                    geoTelemetry.nearest_corridor?.name_en ?? geoTelemetry.nearest_corridor?.name_pt ?? "—",
                    geoTelemetry.nearest_corridor?.name_fr ?? geoTelemetry.nearest_corridor?.name_en ?? geoTelemetry.nearest_corridor?.name_pt ?? "—",
                  )}{" "}
                  · {geoTelemetry.nearest_corridor?.distance_km ?? "—"} km
                </p>
                <p className="text-[11px] text-teal-700">
                  {tri(
                    locale,
                    geoTelemetry.nearest_corridor?.band_label_pt ?? "",
                    geoTelemetry.nearest_corridor?.band_label_en ?? geoTelemetry.nearest_corridor?.band_label_pt ?? "",
                    geoTelemetry.nearest_corridor?.band_label_fr ?? geoTelemetry.nearest_corridor?.band_label_en ?? geoTelemetry.nearest_corridor?.band_label_pt ?? "",
                  )}
                </p>
              </div>
              <div className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs">
                <span className="text-zinc-500">{tri(locale, "Porto marítimo:", "Seaport:", "Port maritime :")}</span>
                <p className="font-semibold text-zinc-900">
                  {geoTelemetry.nearest_port?.name} · {geoTelemetry.nearest_port?.road_distance_km} km
                </p>
              </div>
              <div className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs">
                <span className="text-zinc-500">{tri(locale, "Rede Eléctrica:", "Power Grid:", "Réseau Électrique :")}</span>
                <p className="font-semibold text-zinc-900">
                  {geoTelemetry.distance_to_power_grid_km != null
                    ? `${geoTelemetry.distance_to_power_grid_km} km${geoTelemetry.power_facility_name ? ` (${geoTelemetry.power_facility_name})` : ""}`
                    : tri(
                        locale,
                        "Sem registo OSM próximo (considerar geração solar/off-grid)",
                        "No nearby OSM grid node (consider solar/off-grid)",
                        "Aucun nœud électrique OSM proche (envisager solaire/hors-réseau)",
                      )}
                </p>
              </div>
              <div className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs">
                <span className="text-zinc-500">{tri(locale, "Recurso Hídrico (Água):", "Water Resource:", "Ressource Hydrique (Eau) :")}</span>
                <p className="font-semibold text-zinc-900">
                  {geoTelemetry.distance_to_water_km != null
                    ? `${geoTelemetry.distance_to_water_km} km${geoTelemetry.water_source_name ? ` (${geoTelemetry.water_source_name})` : ""}`
                    : tri(locale, "Sem fonte superficial OSM próxima", "No nearby OSM surface water", "Aucune source d'eau OSM proche")}
                </p>
              </div>
              <div className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs">
                <span className="text-zinc-500">{tri(locale, "Estrada / Ferrovia:", "Road / Rail:", "Route / Rail :")}</span>
                <p className="font-semibold text-zinc-900">
                  {tri(locale, "Estrada", "Road", "Route")}: {geoTelemetry.distance_to_road_km != null ? `${geoTelemetry.distance_to_road_km} km` : "N/D"} · {tri(locale, "Ferrovia", "Rail", "Rail")}:{" "}
                  {geoTelemetry.distance_to_railway_km != null ? `${geoTelemetry.distance_to_railway_km} km` : "N/D"}
                </p>
              </div>
            </div>
          ) : null}
        </div>
        {isAngola ? (
          <PhoneInput
            label={tri(locale, "Telefone da empresa", "Company phone", "Téléphone de l'entreprise")}
            value={w.company_phone || ""}
            onValueChange={(raw) =>
              form.setValue("company_phone", raw, { shouldValidate: true })
            }
            error={form.formState.errors.company_phone?.message}
            hint={tri(locale, "Opcional · 9 dígitos começando por 9", "Optional · 9 digits starting with 9", "Optionnel · 9 chiffres commençant par 9")}
          />
        ) : (
          <Input
            label={tri(locale, "Telefone da entidade (Opcional)", "Entity phone (Optional)", "Téléphone de l'entité (Optionnel)")}
            placeholder="Ex: +27 11 000 0000 / +234 1 000 0000"
            value={w.company_phone || ""}
            onChange={(e) =>
              form.setValue("company_phone", e.target.value, { shouldValidate: true })
            }
            error={form.formState.errors.company_phone?.message}
          />
        )}
        <Input
          label={tri(locale, "Email da empresa", "Company email", "E-mail de l'entreprise")}
          type="email"
          placeholder="contacto@empresa.co.ao"
          {...form.register("company_email")}
          error={form.formState.errors.company_email?.message}
        />
        <div className="md:col-span-2">
          <Input
            label={tri(locale, "Website", "Website", "Site web")}
            placeholder="https://www.empresa.co.ao"
            {...form.register("company_website")}
            error={form.formState.errors.company_website?.message}
          />
        </div>
      </div>
    </section>
  );
}
