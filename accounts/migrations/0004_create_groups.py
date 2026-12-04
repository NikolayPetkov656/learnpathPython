from django.contrib.auth.management import create_permissions
from django.db import migrations

PERMISSION_APPS = ["roadmaps", "steps", "resources", "reviews"]

GROUP_PERMISSIONS = {
    "Moderators": [
        ("roadmaps", "view_roadmap"),
        ("roadmaps", "delete_roadmap"),
        ("steps", "view_step"),
        ("steps", "delete_step"),
        ("resources", "view_resource"),
        ("resources", "delete_resource"),
        ("reviews", "view_review"),
        ("reviews", "delete_review"),
    ],
    "Content Editors": [
        ("roadmaps", "view_roadmap"),
        ("roadmaps", "change_roadmap"),
        ("steps", "view_step"),
        ("steps", "change_step"),
        ("resources", "view_resource"),
        ("resources", "change_resource"),
    ],
}


def create_groups(apps, schema_editor):
    for label in PERMISSION_APPS:
        app_config = apps.get_app_config(label)
        app_config.models_module = True
        create_permissions(
            app_config,
            apps=apps,
            verbosity=0,
            using=schema_editor.connection.alias,
        )
        app_config.models_module = None

    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")

    for name, codenames in GROUP_PERMISSIONS.items():
        group, _ = Group.objects.get_or_create(name=name)
        group.permissions.set(
            Permission.objects.get(
                content_type__app_label=app_label, codename=codename
            )
            for app_label, codename in codenames
        )


def delete_groups(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Group.objects.filter(name__in=GROUP_PERMISSIONS).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0003_create_missing_profiles"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
        ("roadmaps", "0003_roadmap_owner"),
        ("steps", "0001_initial"),
        ("resources", "0002_resource_owner"),
        ("reviews", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_groups, delete_groups),
    ]
