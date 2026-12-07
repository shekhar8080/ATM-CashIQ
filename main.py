
# import argparse


# def main():

#     parser = argparse.ArgumentParser(
#         description="ATM-CashIQ Pipeline"
#     )

#     parser.add_argument(
#         "command",
#         choices=[
#             "generate",
#             "etl",
#             "all"
#         ],
#         help="Pipeline command to execute"
#     )

#     args = parser.parse_args()

#     if args.command in ("generate", "all"):

#         from src.data_generation.generate_data import (
#             main as generate_data
#         )

#         generate_data()

#     if args.command in ("etl", "all"):

#         from src.etl.run_etl import (
#             main as run_etl
#         )

#         run_etl()


# if __name__ == "__main__":

#     main()

import argparse


def main():

    parser = argparse.ArgumentParser(
        description="ATM-CashIQ Pipeline"
    )

    parser.add_argument(
        "command",
        choices=[
            "generate",
            "etl",
            "eda",
            "all"
        ]
    )

    args = parser.parse_args()

    if args.command in ("generate", "all"):

        from src.data_generation.generate_data import (
            main as generate_data
        )

        generate_data()

    if args.command in ("etl", "all"):

        from src.etl.run_etl import (
            main as run_etl
        )

        run_etl()

    if args.command in ("eda", "all"):

        from src.eda.run_eda import (
            main as run_eda
        )

        run_eda()


if __name__ == "__main__":

    main()