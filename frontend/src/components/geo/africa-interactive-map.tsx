"use client";

import { useEffect, useRef, useState } from "react";
import { Layers } from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { AfricaCorridor, AfricaPort, GeoPortfolioProject } from "@/lib/types/geo";

interface LeafletMapLike {
  setView: (center: [number, number], zoom: number) => LeafletMapLike;
  on: (event: string, cb: (ev: { latlng: { lat: number; lng: number } }) => void) => void;
  remove: () => void;
}

interface LeafletLayerGroupLike {
  clearLayers: () => void;
  addTo: (map: LeafletMapLike) => LeafletLayerGroupLike;
}

interface LeafletLayerLike {
  bindPopup: (html: string) => LeafletLayerLike;
  bindTooltip: (txt: string) => LeafletLayerLike;
  on: (ev: string, cb: () => void) => LeafletLayerLike;
  addTo: (target: LeafletLayerGroupLike) => LeafletLayerLike;
}

interface LeafletStaticLike {
  map: (el: HTMLElement, opts?: Record<string, unknown>) => LeafletMapLike;
  tileLayer: (url: string, opts?: Record<string, unknown>) => {
    addTo: (target: LeafletMapLike) => unknown;
    remove: () => void;
  };
  layerGroup: () => LeafletLayerGroupLike;
  circleMarker: (
    latlng: [number, number],
    opts?: Record<string, unknown>,
  ) => LeafletLayerLike;
  circle: (
    latlng: [number, number],
    opts?: Record<string, unknown>,
  ) => { addTo: (target: LeafletLayerGroupLike) => unknown };
  polyline: (
    latlngs: [number, number][],
    opts?: Record<string, unknown>,
  ) => LeafletLayerLike;
}

declare global {
  interface Window {
    L?: LeafletStaticLike;
  }
}

let leafletLoaderPromise: Promise<LeafletStaticLike | null> | null = null;

function ensureLeafletLoaded(): Promise<LeafletStaticLike | null> {
  if (typeof window === "undefined") return Promise.resolve(null);
  if (window.L) return Promise.resolve(window.L);
  if (leafletLoaderPromise) return leafletLoaderPromise;

  leafletLoaderPromise = new Promise((resolve) => {
    if (!document.getElementById("va-leaflet-css")) {
      const link = document.createElement("link");
      link.id = "va-leaflet-css";
      link.rel = "stylesheet";
      link.href = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css";
      document.head.appendChild(link);
    }
    const existing = document.getElementById("va-leaflet-js") as HTMLScriptElement | null;
    if (existing && window.L) {
      resolve(window.L);
      return;
    }
    const script = document.createElement("script");
    script.id = "va-leaflet-js";
    script.src = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js";
    script.async = true;
    script.onload = () => resolve(window.L ?? null);
    script.onerror = () => resolve(null);
    document.head.appendChild(script);
  });
  return leafletLoaderPromise;
}

export interface AfricaInteractiveMapProps {
  center?: [number, number];
  zoom?: number;
  heightClassName?: string;
  selectedPoint?: { lat: number; lng: number; label?: string } | null;
  radiusKm?: number | null;
  projects?: GeoPortfolioProject[];
  corridors?: AfricaCorridor[];
  ports?: AfricaPort[];
  interactiveSelect?: boolean;
  onSelectPoint?: (lat: number, lng: number) => void;
  onSelectProject?: (project: GeoPortfolioProject) => void;
}

export function AfricaInteractiveMap({
  center = [-8.8383, 13.2344],
  zoom = 5,
  heightClassName = "h-72",
  selectedPoint = null,
  radiusKm = null,
  projects = [],
  corridors = [],
  ports = [],
  interactiveSelect = false,
  onSelectPoint,
  onSelectProject,
}: AfricaInteractiveMapProps) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<LeafletMapLike | null>(null);
  const overlayRef = useRef<LeafletLayerGroupLike | null>(null);
  const tileRef = useRef<{ remove: () => void } | null>(null);
  const onSelectPointRef = useRef(onSelectPoint);
  const onSelectProjectRef = useRef(onSelectProject);

  onSelectPointRef.current = onSelectPoint;
  onSelectProjectRef.current = onSelectProject;

  const [ready, setReady] = useState(false);
  const [tileMode, setTileMode] = useState<"osm" | "satellite">("osm");
  const [loadFailed, setLoadFailed] = useState(false);

  // Initialize map once
  useEffect(() => {
    let active = true;
    void ensureLeafletLoaded().then((L) => {
      if (!active || !containerRef.current) return;
      if (!L) {
        setLoadFailed(true);
        return;
      }
      if (mapRef.current) return;
      const map = L.map(containerRef.current, { zoomControl: true }).setView(center, zoom);
      const overlay = L.layerGroup().addTo(map);
      if (interactiveSelect) {
        map.on("click", (ev) => {
          onSelectPointRef.current?.(
            Number(ev.latlng.lat.toFixed(6)),
            Number(ev.latlng.lng.toFixed(6)),
          );
        });
      }
      mapRef.current = map;
      overlayRef.current = overlay;
      setReady(true);
    });
    return () => {
      active = false;
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
        overlayRef.current = null;
        tileRef.current = null;
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Switch tile layer (OSM Streets vs Esri World Satellite)
  useEffect(() => {
    if (!ready || !window.L || !mapRef.current) return;
    if (tileRef.current) tileRef.current.remove();
    const url =
      tileMode === "satellite"
        ? "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        : "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
    const layer = window.L.tileLayer(url, {
      maxZoom: 18,
      attribution: tileMode === "satellite" ? "Esri World Imagery" : "© OpenStreetMap",
    });
    layer.addTo(mapRef.current);
    tileRef.current = layer;
  }, [ready, tileMode]);

  // Re-center only when explicit center/zoom updates significantly
  useEffect(() => {
    if (!ready || !mapRef.current) return;
    mapRef.current.setView(center, zoom);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, center[0], center[1], zoom]);

  // Render corridors, ports, projects, selected pin & radius circle
  useEffect(() => {
    if (!ready || !window.L || !overlayRef.current) return;
    const L = window.L;
    const group = overlayRef.current;
    group.clearLayers();
    const esc = (raw: string | number | null | undefined) =>
      String(raw ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");

    for (const cor of corridors) {
      if (cor.points.length >= 2) {
        L.polyline(cor.points, {
          color: cor.color || "#D97706",
          weight: 3.5,
          opacity: 0.78,
          dashArray: "6 4",
        })
          .bindTooltip(`${esc(cor.name_pt)} (${esc(cor.mode)})`)
          .addTo(group);
      }
    }

    for (const port of ports) {
      L.circleMarker([port.lat, port.lng], {
        radius: 5,
        color: "#0369A1",
        fillColor: "#0284C7",
        fillOpacity: 0.9,
        weight: 1.5,
      })
        .bindPopup(`<b>${t3("Porto", "Port", "Port")}: ${esc(port.name)}</b><br/>${t3("País", "Country", "Pays")}: ${esc(port.country)}`)
        .addTo(group);
    }

    for (const proj of projects) {
      const isApproved = proj.status === "approved";
      const marker = L.circleMarker([proj.latitude, proj.longitude], {
        radius: 7,
        color: isApproved ? "#065F46" : "#1E3A8A",
        fillColor: isApproved ? "#059669" : "#3B82F6",
        fillOpacity: 0.9,
        weight: 2,
      });
      marker.bindPopup(
        `<div style="font-size:12px;"><b>${esc(proj.name)}</b><br/>${esc(proj.company_name)}<br/>${t3("Sector", "Sector", "Secteur")}: ${esc(proj.sector)} · ${esc(proj.country)}<br/>Invest.: USD ${proj.investment_usd.toLocaleString(intlLocale)}</div>`,
      );
      marker.on("click", () => {
        onSelectProjectRef.current?.(proj);
      });
      marker.addTo(group);
    }

    if (selectedPoint) {
      if (radiusKm && radiusKm > 0) {
        L.circle([selectedPoint.lat, selectedPoint.lng], {
          radius: radiusKm * 1000,
          color: "#D97706",
          fillColor: "#D97706",
          fillOpacity: 0.08,
          weight: 1.5,
          dashArray: "4 4",
        }).addTo(group);
      }
      L.circleMarker([selectedPoint.lat, selectedPoint.lng], {
        radius: 9,
        color: "#9A3412",
        fillColor: "#D97706",
        fillOpacity: 1,
        weight: 2.5,
      })
        .bindPopup(esc(selectedPoint.label || `${t3("Ponto", "Point", "Point")}: ${selectedPoint.lat}, ${selectedPoint.lng}`))
        .addTo(group);
    }
  }, [ready, corridors, ports, projects, selectedPoint, radiusKm, locale, intlLocale]);

  return (
    <div className="relative overflow-hidden rounded-xl border border-slate-300 bg-slate-100">
      <div className="absolute right-2.5 top-2.5 z-[400] flex items-center gap-1 rounded-lg bg-white/95 p-1 shadow-sm border border-slate-200">
        <button
          type="button"
          onClick={() => setTileMode((m) => (m === "osm" ? "satellite" : "osm"))}
          className="inline-flex items-center gap-1 rounded px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-100"
        >
          <Layers className="h-3.5 w-3.5 text-[#0B2265]" />
          {tileMode === "osm"
            ? t3("Vista Satélite", "Satellite View", "Vue Satellite")
            : t3("Mapa Estradas", "Street Map", "Carte Routière")}
        </button>
      </div>

      {loadFailed ? (
        <div className={`flex ${heightClassName} items-center justify-center p-4 text-center text-xs text-slate-600`}>
          {t3(
            "Mapa interactivo indisponível offline; a telemetria espacial e os cálculos geodésicos continuam activos.",
            "Interactive map unavailable offline; spatial telemetry and geodesic calculations remain active.",
            "Carte interactive indisponible hors ligne ; la télémétrie spatiale et les calculs géodésiques restent actifs.",
          )}
        </div>
      ) : (
        <div ref={containerRef} className={`w-full ${heightClassName}`} />
      )}
    </div>
  );
}
