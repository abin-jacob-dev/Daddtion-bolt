from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


APP_DEPENDENCIES = {
    "accounts": ["core", "students"],
    "students": ["accounts"],
    "attendance": ["accounts", "students", "notifications"],
    "analytics": ["accounts", "attendance", "students"],
    "reports": ["accounts", "analytics", "students"],
    "notifications": ["attendance", "accounts"],
    "core": [],
}
REQUIRED_SECTIONS = (
    "## Responsibility",
    "## Dependencies",
    "## Public contracts",
    "## Invariants",
    "## Implementation state",
    "## Validation",
    "## Next risks",
    "## Change guardrails",
)


class Command(BaseCommand):
    help = "Print or validate the smallest relevant project context."

    def add_arguments(self, parser):
        parser.add_argument("app", nargs="?", help="Target app, such as attendance or accounts")
        parser.add_argument("--paths-only", action="store_true", help="Print paths without file contents")
        parser.add_argument("--validate", action="store_true", help="Validate every app context file")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        if options["validate"]:
            self.validate_contexts(root)
            self.stdout.write(self.style.SUCCESS("Context files are complete."))
            return

        app = options.get("app")
        if not app:
            raise CommandError("Provide an app or use --validate")
        app = app.removeprefix("apps/")
        if app not in APP_DEPENDENCIES:
            raise CommandError("Unknown app: {}".format(app))

        app_names = [app, *APP_DEPENDENCIES[app]]
        paths = self.shared_paths(root) + [root / "apps" / name / "CONTEXT.md" for name in app_names]
        self.print_paths(paths, root, options["paths_only"])

    def shared_paths(self, root):
        return [
            root / "docs" / "PROJECT_CONTEXT.md",
            root / "docs" / "PHASE_STATUS.md",
            root / "docs" / "DATA_RULES.md",
            root / "docs" / "ROUTES.md",
            root / "docs" / "CONTEXT_INDEX.md",
            root / "docs" / "CHANGE_PROTOCOL.md",
            root / "docs" / "DECISIONS.md",
        ]

    def validate_contexts(self, root):
        paths = self.shared_paths(root)
        for app in APP_DEPENDENCIES:
            paths.append(root / "apps" / app / "CONTEXT.md")
        missing = [path for path in paths if not path.exists()]
        if missing:
            raise CommandError("Missing context file(s): {}".format(", ".join(map(str, missing))))
        errors = []
        for path in paths:
            if path.name == "CONTEXT.md":
                text = path.read_text(encoding="utf-8")
                errors.extend("{} missing {}".format(path, section) for section in REQUIRED_SECTIONS if section not in text)
        if errors:
            raise CommandError("\n".join(errors))

    def print_paths(self, paths, root, paths_only):
        for index, path in enumerate(paths):
            if not path.exists():
                raise CommandError("Missing context file: {}".format(path))
            if index:
                self.stdout.write("\n" + "=" * 72 + "\n")
            self.stdout.write("# {}".format(path.relative_to(root)))
            if not paths_only:
                self.stdout.write(path.read_text(encoding="utf-8"))
