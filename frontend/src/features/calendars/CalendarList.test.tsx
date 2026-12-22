import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { CalendarList } from "./CalendarList";
import { calendarsApi } from "../../api/calendars";

const auth = vi.hoisted(() => ({ currentUser: { is_superadmin: true } }));
vi.mock("../../context/AuthContext", () => ({ useAuth: () => auth }));

vi.mock("../../api/calendars", () => ({
  calendarsApi: {
    list: vi.fn().mockResolvedValue([]),
    getAreaPolicy: vi.fn().mockResolvedValue({ new_calendar_area_policy: "three_areas" }),
    setAreaPolicy: vi.fn().mockResolvedValue({ new_calendar_area_policy: "pista_disponible" }),
    getGrid: vi.fn().mockResolvedValue({ version: { status: "draft" }, slots: [] }),
    create: vi.fn().mockResolvedValue({
      id: "cal-1",
      year: 2026,
      month: 5,
      status: "draft",
      generation_mode: "manual",
      created_by: null,
      approved_by: null,
      created_at: "2026-05-01T00:00:00Z",
      updated_at: "2026-05-01T00:00:00Z",
      approved_at: null,
    }),
  },
}));

function renderList() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <CalendarList onSelect={vi.fn()} />
    </QueryClientProvider>,
  );
}

describe("CalendarList", () => {
  it("reserva la política de áreas para superadmin y no la consulta para otros roles", async () => {
    auth.currentUser.is_superadmin = false;
    renderList();
    await screen.findByText("No hay calendarios registrados.");
    expect(screen.queryByRole("heading", { name: "Áreas para calendarios nuevos" })).not.toBeInTheDocument();
    expect(calendarsApi.getAreaPolicy).not.toHaveBeenCalled();
    auth.currentUser.is_superadmin = true;
  });

  it("permite guardar explícitamente Pista y Disponible para calendarios nuevos", async () => {
    renderList();
    const userEvent = await import("@testing-library/user-event");
    const policyRadios = await screen.findAllByRole("radio");
    await userEvent.default.click(policyRadios[1]);
    await userEvent.default.click(screen.getByRole("button", { name: /Guardar política/i }));
    await waitFor(() => expect(calendarsApi.setAreaPolicy).toHaveBeenCalledWith("pista_disponible", undefined));
  });

  it("permite aplicar la política al calendario vacío en borrador elegido", async () => {
    vi.mocked(calendarsApi.list).mockResolvedValueOnce([{
      id: "jan-2027", year: 2027, month: 1, status: "draft", generation_mode: "manual",
      area_policy: "three_areas", created_by: null, approved_by: null,
      created_at: "", updated_at: "", approved_at: null,
    }]);
    renderList();
    const userEvent = await import("@testing-library/user-event");
    const target = await screen.findByRole("option", { name: "Enero 2027" });
    await userEvent.default.selectOptions(target.parentElement as HTMLSelectElement, "jan-2027");
    await userEvent.default.click((await screen.findAllByRole("radio"))[1]);
    await userEvent.default.click(screen.getByRole("button", { name: /Guardar política/i }));
    await waitFor(() => expect(calendarsApi.setAreaPolicy).toHaveBeenCalledWith("pista_disponible", "jan-2027"));
  });

  it("habilita calendarios en modo manual para que abran vacíos", async () => {
    renderList();
    const userEvent = await import("@testing-library/user-event");

    await screen.findByText("No hay calendarios registrados.");
    await userEvent.default.click(screen.getByRole("button", { name: /nuevo calendario/i }));
    await userEvent.default.click(screen.getByRole("button", { name: /habilitar calendario/i }));

    const now = new Date();
    await waitFor(() => {
      expect(calendarsApi.create).toHaveBeenCalledWith(now.getFullYear(), now.getMonth() + 1, "manual");
    });
  });
});
