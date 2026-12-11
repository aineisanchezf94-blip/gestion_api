from django.urls import reverse
from rest_framework.renderers import BrowsableAPIRenderer


class TareaBrowsableAPIRenderer(BrowsableAPIRenderer):
    template = "app_api/tareas_api.html"

    def get_context(self, data, accepted_media_type, renderer_context):
        context = super().get_context(
            data,
            accepted_media_type,
            renderer_context,
        )
        view = renderer_context["view"]
        context["task_collection"] = (
            getattr(view, "action", None) == "list"
            and renderer_context["response"].status_code == 200
        )
        context["task_action_rows"] = []

        if not context["task_collection"]:
            return context

        context["name"] = "Tareas"
        breadcrumbs = list(context.get("breadcrumblist", []))
        if breadcrumbs:
            breadcrumbs[-1] = ("Tareas", breadcrumbs[-1][1])
            context["breadcrumblist"] = breadcrumbs

        if isinstance(data, dict):
            tasks = data.get("results", [])
        elif isinstance(data, list):
            tasks = data
        else:
            tasks = []

        context["task_action_rows"] = [
            {
                **task,
                "detail_url": reverse(
                    "tarea-detail",
                    kwargs={"pk": task["id"]},
                ),
            }
            for task in tasks
        ]
        context["task_states"] = (
            view.get_serializer().fields["estado"].choices.items()
        )
        return context
