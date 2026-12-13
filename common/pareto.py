
def dominates(a, b):
    """Comprueba si a domina a b en minimizacion."""

    return (
        all(x <= y for x, y in zip(a, b))
        and any(x < y for x, y in zip(a, b))
    )


class ParetoArchive:
    """Almacena soluciones factibles no dominadas."""

    def __init__(self):

        self.solutions = []

    def add(self, result):
        """Incorpora una solucion no dominada."""

        if not result.feasible:
            return False

        objectives = result.objectives

        for solution in self.solutions:

            if (
                solution.objectives == objectives
                or dominates(
                    solution.objectives,
                    objectives
                )
            ):
                return False

        self.solutions = [
            solution
            for solution in self.solutions
            if not dominates(
                objectives,
                solution.objectives
            )
        ]

        self.solutions.append(result)

        return True

    def dominates_bound(self, bound):
        """Comprueba si una cota puede descartarse."""

        return any(
            all(
                x <= y
                for x, y in zip(
                    solution.objectives,
                    bound
                )
            )
            for solution in self.solutions
        )

    def get_solutions(self):

        return sorted(
            self.solutions,
            key=lambda result: result.objectives
        )

    def __len__(self):

        return len(self.solutions)
