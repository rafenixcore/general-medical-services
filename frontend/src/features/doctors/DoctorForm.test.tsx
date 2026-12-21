import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { DoctorForm } from "./DoctorForm";

const mockSetWeekly = vi.fn().mockResolvedValue({});
const mockSetMonthly = vi.fn().mockResolvedValue({});
const mockSetRecurring = vi.fn().mockResolvedValue({});
const mockCreateDoctor = vi.fn().mockResolvedValue({ id: "d-new", name: "TEST" });
const mockUpdateDoctor = vi.fn().mockResolvedValue({ id: "d-edit", name: "TEST" });

vi.mock("../../api/doctors", () => ({
  doctorsApi: {
    create: (...args: unknown[]) => mockCreateDoctor(...args),
    update: (...args: unknown[]) => mockUpdateDoctor(...args),
    list: vi.fn().mockResolvedValue({ items: [], total: 0 }),
    listServiceAreas: vi.fn().mockResolvedValue([
      { id: "area-e", display_name: "Emergencia", code: "emergencia", active: true },
      { id: "area-p", display_name: "Pista", code: "pista", active: true },
      { id: "area-d", display_name: "Disponible", code: "disponible", active: true },
    ]),
    listRanks: vi.fn().mockResolvedValue([
      { id: "rank-active", name: "Capitán", abbreviation: "Cap.", active: true },
      { id: "rank-inactive", name: "Mayor", abbreviation: "May.", active: false },
    ]),
    listDepartments: vi.fn().mockResolvedValue([
      { id: "dept-1", name: "Recursos Humanos", normalized_name: "recursos humanos", active: true },
    ]),
  },
  availabilityApi: {
    setWeekly: (...args: unknown[]) => mockSetWeekly(...args),
    setMonthly: (...args: unknown[]) => mockSetMonthly(...args),
    setRecurring: (...args: unknown[]) => mockSetRecurring(...args),
  },
}));

function renderForm() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <DoctorForm onClose={vi.fn()} />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("DoctorForm availability", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("solo ofrece Pista y Disponible y permite guardar sin áreas", async () => {
    renderForm();
    await screen.findByText("Pista");
    expect(screen.queryByLabelText("Emergencia")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Pista")).not.toBeChecked();
    expect(screen.getByLabelText("Disponible")).not.toBeChecked();
    fireEvent.change(screen.getByLabelText("Nombre"), { target: { value: "Ana" } });
    fireEvent.change(screen.getByLabelText("Apellido"), { target: { value: "García" } });
    fireEvent.change(screen.getByLabelText(/Teléfono/i), { target: { value: "8095551234" } });
    fireEvent.click(screen.getByLabelText("Lun"));
    fireEvent.click(screen.getByRole("button", { name: /Guardar/i }));
    await waitFor(() => expect(mockCreateDoctor).toHaveBeenCalledWith(expect.objectContaining({ allowed_area_ids: [] })));
  });

  it("shows weekly day chips by default", () => {
    renderForm();
    expect(screen.getByText(/Mismos días/)).toBeInTheDocument();
    expect(screen.getByText("Lun")).toBeInTheDocument();
    expect(screen.getByText("Dom")).toBeInTheDocument();
  });

  it("monthly mode habilita el modo sin calendario (días se dan desde el listado)", () => {
    renderForm();
    fireEvent.click(screen.getByText(/Avisa sus días/));
    // Sin calendario: solo la nota que remite al botón de la columna Disponibilidad
    expect(screen.getByText(/Asignar días/)).toBeInTheDocument();
    expect(screen.queryByText("15")).not.toBeInTheDocument();
  });

  it("shows recurring selectors when recurring toggle selected", () => {
    renderForm();
    fireEvent.click(screen.getByText(/Día fijo/));
    expect(screen.getByText("Última")).toBeInTheDocument();
    expect(screen.getByText("Vie")).toBeInTheDocument();
  });

  it("toggles day checkbox selection on click", () => {
    renderForm();
    const lunCheckbox = screen.getByLabelText("Lun");
    expect(lunCheckbox).not.toBeChecked();
    fireEvent.click(lunCheckbox);
    expect(lunCheckbox).toBeChecked();
    fireEvent.click(lunCheckbox);
    expect(lunCheckbox).not.toBeChecked();
  });

  it("sends selected department when creating a doctor", async () => {
    renderForm();

    fireEvent.change(screen.getByLabelText("Nombre"), {
      target: { value: "Ana" },
    });
    fireEvent.change(screen.getByLabelText("Apellido"), {
      target: { value: "García" },
    });
    fireEvent.change(screen.getByLabelText(/Teléfono/i), {
      target: { value: "8095551234" },
    });
    await screen.findByText("Recursos Humanos");
    fireEvent.change(screen.getByLabelText("Departamento"), {
      target: { value: "dept-1" },
    });
    fireEvent.click(screen.getByLabelText("Lun"));
    fireEvent.click(screen.getByLabelText("Pista"));
    fireEvent.click(screen.getByRole("button", { name: /Guardar/i }));

    await waitFor(() => {
      expect(mockCreateDoctor).toHaveBeenCalledWith(
        expect.objectContaining({
          first_name: "Ana",
          last_name: "García",
          name: "Ana García",
          department_id: "dept-1",
          allowed_area_ids: ["area-p"],
        })
      );
    });
  });

  it("only shows active ranks in the rank dropdown", async () => {
    renderForm();

    await screen.findByText("Capitán");

    expect(screen.getByRole("option", { name: "Capitán" })).toBeInTheDocument();
    expect(screen.queryByRole("option", { name: "Mayor" })).not.toBeInTheDocument();
  });

  it("preserva las dos áreas elegidas por el encargado al editar", async () => {
    render(
      <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
        <MemoryRouter><DoctorForm doctor={{
          id: "d-edit", name: "Ana García", sex: "female", rank_id: null, department_id: null,
          notes: null, active: true, service_active: true, service_inactive_reason_id: null,
          service_inactive_detail: null, participa_misiones: true, whatsapp_phone: "8095551234",
          has_telegram: true, monthly_service_target: 3, monthly_service_max: 3,
          monthly_service_limit_mode: "warn_only", availability_mode: "weekly",
          allowed_area_ids: ["area-p", "area-d"], scheduling_category: "calendar",
        }} onClose={vi.fn()} /></MemoryRouter>
      </QueryClientProvider>
    );
    expect(await screen.findByLabelText("Pista")).toBeChecked();
    expect(screen.getByLabelText("Disponible")).toBeChecked();
  });
});
