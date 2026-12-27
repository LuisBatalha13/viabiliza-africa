"use client";

import { useEffect, useState } from "react";
import { Printer, ShieldCheck } from "lucide-react";

import {
  institutionalFrontsApi,
  type CountryDataProtectionLaw,
} from "@/lib/api/institutional-fronts-api";

export function DataProtection30CountriesSection() {
  const [countries, setCountries] = useState<CountryDataProtectionLaw[]>([]);

  useEffect(() => {
    void institutionalFrontsApi
      .list30CountryLaws()
      .then((res) => setCountries(res.countries ?? []))
      .catch(() => {});
  }, []);

  return (
    <section className="mx-auto max-w-5xl px-4 pb-16 sm:px-6">
      <div className="rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-[0.16em] text-emerald-700">
              <ShieldCheck className="h-4 w-4" />
              Matriz Pan-Africana de Conformidade · 30 Países
            </p>
            <h2 className="mt-1 text-xl font-bold text-zinc-900">
              Protecção de Dados, Transferência Internacional & Anexo DPA Institucional
            </h2>
            <p className="mt-1.5 text-xs leading-relaxed text-zinc-600">
              A plataforma aplica isolamento por organização (Row-Level Security), encriptação TLS/AES-256,
              supressão estatística <strong>k ≥ 5</strong> em todos os benchmarks agregados e direitos DSAR
              self-service em <code>/preferencias</code>. Contacto do Encarregado de Protecção de Dados (DPO):{" "}
              <a href="mailto:privacidade@viabiliza.africa" className="font-semibold text-emerald-700 hover:underline">
                privacidade@viabiliza.africa
              </a>
              .
            </p>
          </div>
          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-300 bg-zinc-50 px-3 py-2 text-xs font-semibold text-zinc-800 hover:bg-zinc-100 print:hidden"
          >
            <Printer className="h-3.5 w-3.5" />
            Imprimir Política / Anexo DPA (PDF)
          </button>
        </div>

        <div className="mt-5 overflow-x-auto rounded-xl border border-zinc-200">
          <table className="w-full min-w-[700px] text-left text-xs">
            <thead className="border-b border-zinc-200 bg-zinc-50 text-[10px] uppercase text-zinc-500">
              <tr>
                <th className="px-3 py-2">País</th>
                <th className="px-3 py-2">Diploma Legal Aplicável</th>
                <th className="px-3 py-2">Autoridade Nacional</th>
                <th className="px-3 py-2 text-center">SLA DSAR</th>
                <th className="px-3 py-2">Transferência Internacional</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100">
              {countries.map((c) => (
                <tr key={c.code} className="hover:bg-zinc-50">
                  <td className="px-3 py-2 font-bold text-zinc-900">
                    {c.country} ({c.code})
                  </td>
                  <td className="px-3 py-2 text-zinc-700">{c.law}</td>
                  <td className="px-3 py-2 text-zinc-600">{c.authority}</td>
                  <td className="px-3 py-2 text-center font-mono font-semibold text-emerald-700">{c.dsar_days}d</td>
                  <td className="px-3 py-2 text-zinc-600">{c.cross_border}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}
