"use client";

import { useEffect, useState } from "react";
import { toast } from "sonner";
import { UserPlus } from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { Button } from "@/components/ui/button";
import { PageLoader } from "@/components/ui/spinner";
import { RegisterUserModal } from "@/features/users/components/register-user-modal";
import { tri } from "@/i18n/tri";
import { usersApi } from "@/lib/api/users-api";
import type { User, UserRole } from "@/lib/types/auth";
import { ApiError } from "@/lib/api/http-client";

export function UsersTable() {
  const { locale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [registerOpen, setRegisterOpen] = useState(false);

  async function loadUsers() {
    setLoading(true);
    try {
      const response = await usersApi.list();
      setUsers(response.items);
    } catch (error) {
      const message =
        error instanceof ApiError
          ? error.message
          : tri(locale, "Erro ao carregar utilizadores", "Failed to load users", "Erreur lors du chargement des utilisateurs");
      toast.error(message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadUsers();
  }, []);

  async function toggleUser(user: User) {
    try {
      await usersApi.update(user.id, { is_active: !user.is_active });
      toast.success(t3("Estado actualizado", "Status updated", "Statut mis à jour"));
      void loadUsers();
    } catch (error) {
      const message =
        error instanceof ApiError
          ? error.message
          : t3("Erro ao actualizar utilizador", "Error updating user", "Erreur lors de la mise à jour");
      toast.error(message);
    }
  }

  async function changeRole(user: User, role: UserRole) {
    try {
      await usersApi.updateRole(user.id, role);
      toast.success(t3("Perfil actualizado", "Role updated", "Rôle mis à jour"));
      void loadUsers();
    } catch (error) {
      const message =
        error instanceof ApiError
          ? error.message
          : t3("Erro ao alterar perfil", "Error updating role", "Erreur lors du changement de rôle");
      toast.error(message);
    }
  }

  if (loading) {
    return (
      <PageLoader
        layout="section"
        message={t3("A carregar utilizadores...", "Loading users...", "Chargement des utilisateurs...")}
      />
    );
  }

  return (
    <>
      <div className="mb-4 flex justify-end">
        <Button onClick={() => setRegisterOpen(true)}>
          <UserPlus className="h-4 w-4" /> {t3("Registar utilizador", "Register user", "Créer un utilisateur")}
        </Button>
      </div>

      <div className="overflow-x-auto rounded-xl border bg-white">
        <table className="min-w-full text-sm">
          <thead className="bg-zinc-50 text-left">
            <tr>
              <th className="p-3">{t3("Nome", "Name", "Nom")}</th>
              <th className="p-3">{t3("Email", "Email", "E-mail")}</th>
              <th className="p-3">{t3("Perfil", "Role", "Profil")}</th>
              <th className="p-3">{t3("Estado", "Status", "Statut")}</th>
              <th className="p-3">{t3("Ações", "Actions", "Actions")}</th>
            </tr>
          </thead>
          <tbody>
            {users.map((user) => (
              <tr key={user.id} className="border-t">
                <td className="p-3">{user.full_name}</td>
                <td className="p-3">{user.email}</td>
                <td className="p-3">
                  <select
                    className="rounded border px-2 py-1"
                    value={user.role}
                    onChange={(event) => void changeRole(user, event.target.value as UserRole)}
                  >
                    <option value="admin">{t3("admin", "admin", "admin")}</option>
                    <option value="financial">{t3("financial", "financial", "financier")}</option>
                    <option value="user">{t3("user", "user", "utilisateur")}</option>
                  </select>
                </td>
                <td className="p-3">{user.is_active ? t3("Activo", "Active", "Actif") : t3("Inactivo", "Inactive", "Inactif")}</td>
                <td className="p-3">
                  <button
                    onClick={() => void toggleUser(user)}
                    className="rounded-lg border px-3 py-1 hover:bg-zinc-50"
                  >
                    {user.is_active ? t3("Desactivar", "Deactivate", "Désactiver") : t3("Activar", "Activate", "Activer")}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <RegisterUserModal
        open={registerOpen}
        onClose={() => setRegisterOpen(false)}
        onSuccess={() => void loadUsers()}
      />
    </>
  );
}
