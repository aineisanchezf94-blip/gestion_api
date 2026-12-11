const taskActionFeedback = document.querySelector("#task-action-feedback");

function showTaskActionError(message) {
  taskActionFeedback.textContent = message;
  taskActionFeedback.hidden = false;
}

async function sendTaskRequest(url, options) {
  try {
    const response = await fetch(url, {
      credentials: "same-origin",
      ...options,
    });
    if (!response.ok) {
      const responseBody = await response.text();
      showTaskActionError(
        `Error ${response.status}: ${responseBody || response.statusText}`
      );
      return null;
    }
    return response;
  } catch {
    showTaskActionError("No se pudo conectar con la API de tareas.");
    return null;
  }
}

document.querySelectorAll("[data-task-row]").forEach((row) => {
  const apiUrl = row.dataset.apiUrl;
  const csrfToken = row.querySelector('[name="csrfmiddlewaretoken"]').value;
  const details = row.querySelector("[data-task-details]");
  const editForm = row.querySelector("[data-task-edit-form]");
  const readButton = row.querySelector("[data-task-read]");
  const editToggle = row.querySelector("[data-task-edit-toggle]");

  readButton.addEventListener("click", async () => {
    if (!details.hidden) {
      details.hidden = true;
      readButton.setAttribute("aria-expanded", "false");
      return;
    }

    const response = await sendTaskRequest(apiUrl, {
      headers: { Accept: "application/json" },
    });
    if (!response) return;

    try {
      const task = await response.json();
      details.textContent = [
        `Título: ${task.titulo}`,
        `Descripción: ${task.descripcion || "Sin descripción"}`,
        `Estado: ${task.estado}`,
        `Vencimiento: ${task.fecha_vencimiento || "Sin fecha"}`,
      ].join("\n");
      details.hidden = false;
      readButton.setAttribute("aria-expanded", "true");
    } catch {
      showTaskActionError("La API devolvió una respuesta JSON no válida.");
    }
  });

  editToggle.addEventListener("click", () => {
    editForm.hidden = !editForm.hidden;
    editToggle.setAttribute("aria-expanded", String(!editForm.hidden));
  });

  editForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const formData = new FormData(editForm);
    const payload = {
      titulo: formData.get("titulo"),
      descripcion: formData.get("descripcion"),
      estado: formData.get("estado"),
      fecha_vencimiento: formData.get("fecha_vencimiento") || null,
    };
    const response = await sendTaskRequest(apiUrl, {
      method: "PUT",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
      },
      body: JSON.stringify(payload),
    });
    if (response) window.location.reload();
  });

  row.querySelector("[data-task-delete]").addEventListener(
    "click",
    async () => {
      if (!window.confirm("¿Eliminar esta tarea?")) return;
      const response = await sendTaskRequest(apiUrl, {
        method: "DELETE",
        headers: {
          Accept: "application/json",
          "X-CSRFToken": csrfToken,
        },
      });
      if (response) window.location.reload();
    }
  );
});
