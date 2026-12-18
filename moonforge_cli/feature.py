# SPDX-FileCopyrightText: 2026  Igalia S.L.
# SPDX-License-Identifier: MIT

from pathlib import Path

from . import log, term, utils
from .features import Feature, available_features, get_feature
from .project import Project


HELP_MSG = "Manage project features"

HELP_DESCRIPTION = """The feature command manages Moonforge features.

It can show the list of available features, as well as the details of each
feature.

It also can add and remove features to and from an image.

Examples:

# List the available features
moonforge feature list

# Show the details of the rauc-simple feature
moonforge feature info rauc-simple

# Add the podman feature to the default image
moonforge feature add podman

# Remove the docker feature from the test image
moonforge feature remove --image=test docker

# Update the RAUC_FORCE_REBOOT_ON_UPDATE variable of the rauc-simple feature
moonforge feature update rauc-simple --variable=RAUC_FORCE_REBOOT_ON_UPDATE=0
"""  # noqa: E501


def add_args(parser) -> None:
    parser.add_argument("--image", metavar="NAME", help="The image to build")
    parser.add_argument("--variable", metavar="KEY=VALUE", action="append",
                        dest="variables", default=[], help="layer variables")
    parser.add_argument("action", choices=["add", "info", "list", "remove", "update"], help="action to perform")
    parser.add_argument("features", nargs="*", help="optional list of features to query", default=[])


def run(options) -> int:
    match options.action:
        case "add" | "update":
            if len(options.features) == 0:
                heading = term.heading("usage:")
                command = term.command("moonforge")
                option = term.option("feature")
                print(f"{heading} {command} {option} add [--image=NAME] FEATURE ...")
                return 1
            project_path = Path.cwd()
            project = Project.from_toml(project_path)
            if options.image is None:
                image = project.get_image(project.default_image)
            else:
                try:
                    image = project.get_image(options.image)
                except IndexError as err:
                    log.error(f"{err}")
            add_features: list[str] = [f.name for f in image.features]
            add_features.extend(options.features)
            utils.validate_features(add_features)
            utils.validate_variables(options.variables, add_features)
            for feat in options.features:
                f = get_feature(feat)
                was_added = image.add_feature(f)
                if not was_added and options.action == "add":
                    log.info(f"Feature {f.name} already set in the project")
            for var in options.variables:
                image.add_variable(var)
            project.update_and_save()

        case "remove":
            if len(options.features) == 0:
                heading = term.heading("usage:")
                command = term.command("moonforge")
                option = term.option("feature")
                print(f"{heading} {command} {option} remove [--image=NAME] FEATURE ...")
                return 1
            project_path = Path.cwd()
            project = Project.from_toml(project_path)
            if options.image is None:
                image = project.get_image(project.default_image)
            else:
                try:
                    image = project.get_image(options.image)
                except IndexError as err:
                    log.error(f"{err}")
            rm_features: list[str] = [f.name for f in image.features]
            rm_features.extend(options.features)
            utils.validate_features(rm_features)
            utils.validate_variables(options.variables, rm_features)
            for feat in options.features:
                f = get_feature(feat)
                image.remove_feature(f)
            for var in options.variables:
                image.remove_variable(var)
            project.update_and_save()

        case "list":
            if len(options.features) != 0:
                heading = term.heading("usage:")
                command = term.command("moonforge")
                option = term.option("feature")
                print(f"{heading} {command} {option} list")
                return 1
            res = [term.heading(text="Available features:")]
            max_name_len = 0
            for f in available_features():
                max_name_len = len(f.name) if len(f.name) > max_name_len else max_name_len
            for f in available_features():
                name = term.option(f.name)
                pad = " ".ljust(max_name_len - len(f.name) + 1)
                res.append(f"- {name}:{pad}{f.description}")
            print("\n".join(res))

        case "info":
            if len(options.features) == 0:
                heading = term.heading("usage:")
                command = term.command("moonforge")
                option = term.option("feature")
                print(f"{heading} {command} {option} info FEATURE ...")
                return 1
            info_features: list[Feature] = []
            for feat in options.features:
                try:
                    f = get_feature(feat)
                    info_features.append(f)
                except IndexError as err:
                    log.error(f"{err}")
            for feature in info_features:
                res = []
                res.append(f"{term.heading('Feature:')} {term.bold(feature.name)}")
                res.append("")
                res.append(f"  {feature.description}")
                res.append("")
                if feature.variables is not None:
                    res.append(term.heading("Variables:"))
                    for var in feature.variables:
                        res.append(f"  - {term.green(var.name)}:")
                        res.append(f"    {var.description}")
                        res.append(f"    Default value: {var.default}")
                    res.append("")
                if len(feature.includes) > 0:
                    res.append(term.heading("Includes:"))
                    for include in feature.includes:
                        res.append(f"  - {term.green(include.file)} from {term.green(include.repo)}")
                    res.append("")
                if feature.conflicts is not None and len(feature.conflicts) > 0:
                    res.append(term.heading("Conflicts:"))
                    for conflict in feature.conflicts:
                        res.append(f"  - {term.red(conflict)}")
                    res.append("")
                print("\n".join(res))
    return 0
