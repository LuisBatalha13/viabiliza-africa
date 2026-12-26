"use client";

import { ArrowSquareOut, Play, X } from "@phosphor-icons/react";

import { Button } from "@/components/ui/button";
import { tri } from "@/i18n/tri";
import type { AppLocale } from "@/i18n";
import type { MorningCallEpisode } from "@/lib/types/markets";
import { extractSafeYoutubeEmbedId } from "@/features/markets/lib/morning-call-helpers";

export interface MorningCallEpisodesSectionProps {
  locale: AppLocale;
  youtubeUrl: string | null | undefined;
  featuredEpisode: MorningCallEpisode | null;
  featuredEmbedId: string | null;
  episodes: MorningCallEpisode[];
  episodesMigrationRequired?: boolean;
  selectedEpisode: MorningCallEpisode | null;
  selectedEmbedId: string | null;
  onSelectEpisode: (ep: MorningCallEpisode | null) => void;
}

export function MorningCallEpisodesSection({
  locale,
  youtubeUrl,
  featuredEpisode,
  featuredEmbedId,
  episodes,
  episodesMigrationRequired,
  selectedEpisode,
  selectedEmbedId,
  onSelectEpisode,
}: MorningCallEpisodesSectionProps) {
  return (
    <>
      <section className="mx-auto w-full max-w-6xl px-4 py-10 sm:px-6">
        <div className="mb-5 flex flex-wrap items-end justify-between gap-3 border-b border-white/[0.10] pb-3">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#6EE7B7]">
              {tri(locale, "Biblioteca de Sessões Gravadas", "Recorded Sessions Library", "Bibliothèque des Sessions Enregistrées")}
            </p>
            <h2 className="mt-1 font-display text-xl font-bold text-white">
              {tri(locale, "Episódios do Morning Call Original", "Morning Call Original Episodes", "Épisodes Morning Call Original")}
            </h2>
          </div>
          {youtubeUrl ? (
            <a
              href={youtubeUrl}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/[0.12] bg-white/[0.06] px-3 py-1.5 text-xs font-semibold text-white backdrop-blur-md transition-colors hover:bg-white/[0.12]"
            >
              {tri(locale, "Ver canal completo no YouTube", "View full YouTube channel", "Voir la chaîne YouTube")}
              <ArrowSquareOut className="h-3.5 w-3.5 text-[#8FA89E]" />
            </a>
          ) : null}
        </div>

        {featuredEpisode ? (
          <div className="va-mc-liquid-card mb-6 flex flex-wrap items-center justify-between gap-4 p-5">
            <div className="min-w-0 flex-1 space-y-1.5">
              <div className="flex flex-wrap items-center gap-2 text-[11px]">
                <span className="rounded-lg bg-[#047857]/30 px-2.5 py-0.5 font-bold uppercase tracking-wider text-[#A7F3D0]">
                  {featuredEpisode.status === "live"
                    ? tri(locale, "EM DIRECTO AGORA", "LIVE NOW", "EN DIRECT")
                    : tri(locale, "EMISSÃO EM DESTAQUE", "FEATURED EPISODE", "ÉPISODE À LA UNE")}
                </span>
                <span className="font-mono text-[#9BB0A8] tabular-nums">
                  EP. {featuredEpisode.episode_number} · {featuredEpisode.air_date}
                </span>
                {featuredEpisode.duration_minutes ? (
                  <span className="font-mono text-[#7D968C] tabular-nums">{featuredEpisode.duration_minutes} min</span>
                ) : null}
              </div>
              <h3 className="font-display text-lg font-bold text-white">{featuredEpisode.title}</h3>
              {featuredEpisode.summary ? (
                <p className="max-w-3xl text-xs text-[#9BB0A8]">{featuredEpisode.summary}</p>
              ) : null}
            </div>
            {featuredEmbedId ? (
              <Button
                size="sm"
                onClick={() => onSelectEpisode(featuredEpisode)}
                className="bg-[#047857] text-white hover:bg-[#059669]"
              >
                <Play className="h-3.5 w-3.5" weight="fill" />
                {tri(locale, "Assistir agora", "Watch now", "Regarder")}
              </Button>
            ) : null}
          </div>
        ) : null}

        {episodes.length === 0 ? (
          <div className="va-mc-liquid-card px-6 py-10 text-center text-sm text-[#9BB0A8]">
            {episodesMigrationRequired
              ? tri(
                  locale,
                  "A biblioteca de episódios será activada assim que a migração 077_morning_call_episodes.sql for executada no Supabase.",
                  "The episodes library activates once migration 077_morning_call_episodes.sql is applied in Supabase.",
                  "La bibliothèque sera activée après l'exécution de la migration 077_morning_call_episodes.sql dans Supabase.",
                )
              : tri(
                  locale,
                  "Os próximos episódios gravados do Morning Call Original (08:00–09:15 WAT) serão publicados aqui.",
                  "Upcoming recorded Morning Call Original episodes (08:00–09:15 WAT) will appear here.",
                  "Les prochains épisodes enregistrés du Morning Call Original (08:00–09:15 WAT) seront publiés ici.",
                )}
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {episodes.map((ep) => {
              const vid = extractSafeYoutubeEmbedId(ep.youtube_video_id || ep.youtube_url || null);
              return (
                <article key={ep.id} className="va-mc-liquid-card flex flex-col justify-between p-4">
                  <div>
                    <div className="flex items-center justify-between gap-2 text-[11px]">
                      <span className="rounded-md bg-[#047857]/30 px-2 py-0.5 font-mono font-bold text-[#A7F3D0] tabular-nums">
                        EP. {ep.episode_number}
                      </span>
                      <span className="font-mono text-[#8FA89E]">{ep.air_date}</span>
                    </div>
                    <h3 className="mt-2.5 font-display text-sm font-bold leading-snug text-white">{ep.title}</h3>
                    {ep.summary ? (
                      <p className="mt-1.5 line-clamp-2 text-xs text-[#9BB0A8]">{ep.summary}</p>
                    ) : null}
                  </div>
                  <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-white/[0.08] pt-3">
                    {vid ? (
                      <Button
                        size="sm"
                        onClick={() => onSelectEpisode(ep)}
                        className="bg-[#047857] text-white hover:bg-[#059669]"
                      >
                        <Play className="h-3.5 w-3.5" weight="fill" />
                        {tri(locale, "Assistir", "Watch", "Regarder")}
                      </Button>
                    ) : ep.youtube_url ? (
                      <a
                        href={ep.youtube_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 rounded-lg bg-[#047857] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#059669]"
                      >
                        <Play className="h-3.5 w-3.5" weight="fill" /> YouTube
                      </a>
                    ) : null}
                    {ep.duration_minutes ? (
                      <span className="font-mono text-[11px] text-[#8FA89E] tabular-nums">{ep.duration_minutes} min</span>
                    ) : null}
                    {ep.linkedin_post_url ? (
                      <a
                        href={ep.linkedin_post_url}
                        target="_blank"
                        rel="noreferrer"
                        className="ml-auto text-[11px] font-semibold text-[#6EE7B7] hover:underline"
                      >
                        LinkedIn
                      </a>
                    ) : null}
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>

      {selectedEpisode && selectedEmbedId ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-md"
          role="dialog"
          aria-modal="true"
          onClick={() => onSelectEpisode(null)}
        >
          <div
            className="va-mc-liquid-card w-full max-w-4xl overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-white/[0.10] px-4 py-3">
              <div>
                <p className="font-mono text-[11px] font-bold uppercase tracking-wider text-[#6EE7B7]">
                  EP. {selectedEpisode.episode_number} · {selectedEpisode.air_date}
                </p>
                <h3 className="font-display text-sm font-bold text-white">{selectedEpisode.title}</h3>
              </div>
              <button
                type="button"
                onClick={() => onSelectEpisode(null)}
                className="rounded-lg border border-white/[0.14] bg-white/[0.06] p-1.5 text-white hover:bg-white/[0.14]"
                aria-label={tri(locale, "Fechar", "Close", "Fermer")}
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="aspect-video w-full bg-black">
              <iframe
                src={`https://www.youtube-nocookie.com/embed/${selectedEmbedId}?autoplay=0&rel=0`}
                title={selectedEpisode.title}
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                allowFullScreen
                className="h-full w-full"
              />
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
