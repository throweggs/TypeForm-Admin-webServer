from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import redirect, render, reverse

from data_manager.forms import CapitanLoginUpdateForm, TypeformKeyUpdateForm
from endpoints.aws_api import aws_class, logging
from endpoints.django_tools import create_user, delete_all_users_except


def ping(__):
    """
    Ping the server.
    """
    return HttpResponse("pong")


def capitan_credentials(request):
    """
    Page that allows the user to enter their Capitan credentials.
    """

    if request.method == "POST":

        # Create a form instance and populate it with data from the request (binding):
        form = CapitanLoginUpdateForm(request.POST)

        # Check if the form is valid:
        if form.is_valid():
            delete_all_users_except(aws_class.get_secret("capitan_username"))
            aws_class.update_secrets(
                "capitan",
                [
                    form.cleaned_data["capitan_username"],
                    form.cleaned_data["capitan_password"],
                ],
            )
            create_user(
                form.cleaned_data["capitan_username"],
                form.cleaned_data["capitan_password"],
            )

    # redirect to a new URL:
    return HttpResponseRedirect(reverse("home_page"))


def typeform_key(request):
    """
    Page that allows the user to enter their Capitan credentials.
    """

    if request.method == "POST":

        return HttpResponseRedirect(reverse("home_page"))


@login_required
def list_forms(__):
    """
    Page that lists all the forms in the typeform_forms directory
    """

    list_of_forms = {}
    logging.info("Loading forms from S3 bucket")
    for json_object in aws_class.get_bucket_items("json"):
        filename = json_object.get("Key", "")
        if not filename.endswith(".json"):
            continue

        typeform_data = aws_class.read_json_file(filename)
        if typeform_data is None:
            continue

        title = typeform_data.get("information", {}).get("form_name", "")
        title = title.replace("/", "-").replace("\\", "-")
        title = title.replace('"', "").replace("'", "")

        list_of_forms[(filename.split(".")[0])] = {
            "form_name": title.title(),
            "last_modified_at": typeform_data.get("information", {}).get(
                "last_updated_at", ""
            ),
            "last_submission_at": typeform_data.get("information", {}).get(
                "last_submission_at", ""
            ),
            "created_at": typeform_data.get("information", {}).get("created_at", ""),
            "submissions": typeform_data.get("information", {}).get(
                "submissions_count", 0
            ),
            "history": typeform_data.get("history", []),
        }

    typeform_form = TypeformKeyUpdateForm(
        initial={
            "webhook_address": aws_class.create_ingest_address(),
            "typeform_key": aws_class.get_secret("typeform_key"),
        }
    )

    capitan_form = CapitanLoginUpdateForm(
        initial={
            "email": aws_class.get_secret("capitan_username"),
            "password": aws_class.get_secret("capitan_password"),
        }
    )

    context = {
        "list_of_forms": list_of_forms,
        "typeform_form": typeform_form,
        "capitan_form": capitan_form,
    }

    return render(
        __,
        "data_manager/list_forms.html",
        context=context,
        status=200,
    )


@login_required
def data_manager_history(request, typeform_id=""):
    """
    Function will return the history of the form.
    Args:
        request: GET request from the submission of the form.
        typeform_id: str - The id of the typeform form, which doubles up as the filename.
    Returns:
        The history of the typeform_id.
    """
    typeform_data = aws_class.read_json_file(typeform_id)
    history = typeform_data.get("information", {}).get("history", [])
    context = {
        "context": typeform_data,
        "typeform_id": typeform_id,
        "history": history,
    }
    return render(
        request,
        "data_manager/history.html",
        context=context,
        status=200,
    )


def remove_form(request, typeform_id="", check="check", form_name=""):
    """
    Function will return the history of the form.
    Args:
        request: GET request from the submission of the form.
        typeform_id: str - The id of the typeform form, which doubles up as the filename.
    Returns:
        The history of the typeform_id.
    """
    if "check" in check:
        return render(
            request,
            "data_manager/remove_form.html",
            context={
                "typeform_id": typeform_id,
                "form_name": form_name,
                "history": [],
            },
            status=200,
        )

    if "sure" in check:
        aws_class.delete_json_file(typeform_id)
        return redirect(reverse("list_forms"))
