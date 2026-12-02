import { OfficeView } from "@/features/office/components/office-view";

export default async function EscritorioPage({
  searchParams,
}: {
  searchParams: Promise<{ owner_id?: string; tab?: string }>;
}) {
  const { owner_id: ownerId, tab } = await searchParams;
  const initialTab =
    tab === "projects" || tab === "team" || tab === "clients" ? tab : undefined;
  return <OfficeView ownerId={ownerId} initialTab={initialTab} />;
}
