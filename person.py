"""Вступний приклад до ЛР 1. Перевірка PyContracts на класі Person."""

from contracts import ContractNotRespected, check, contract, new_contract

new_contract("nonblank_text", lambda s: isinstance(s, str) and bool(s.strip()))
new_contract("positive_weight", lambda x: type(x) in (int, float) and 0 < x < float("inf"))
new_contract(
    "country_input",
    lambda c: (
        (isinstance(c, str) and bool(c.strip()))
        or (
            isinstance(c, list)
            and len(c) > 0
            and all(isinstance(v, str) and bool(v.strip()) for v in c)
        )
    ),
)


class Person:
    @contract(name="nonblank_text", age="int,>0", weight="positive_weight", returns="None")
    def __init__(self, name, age, weight):
        self.name = name
        self.age = age
        self.weight = float(weight)
        self.countries = []
        self.validate()

    @contract(returns="None")
    def validate(self):
        check("nonblank_text", self.name)
        check("int,>0", self.age)
        check("positive_weight", self.weight)
        check("list(nonblank_text)", self.countries)
        check("=1", int(len(set(self.countries)) == len(self.countries)))

    @contract(returns="nonblank_text")
    def __str__(self):
        self.validate()
        return f"{self.name}, {self.age}, {self.weight:.2f} kg"

    @property
    @contract(returns="float,>0")
    def get_weight(self):
        self.validate()
        return self.weight

    @contract(kgs="positive_weight", returns="nonblank_text")
    def add_weight(self, kgs):
        self.validate()
        value = self.weight + kgs
        check("positive_weight", value)
        if value <= self.weight:
            raise ValueError("Increment is too small for this weight")
        self.weight = value
        self.validate()
        return str(self)

    @contract(country="country_input", returns="None")
    def add_country(self, country):
        self.validate()
        for item in [country] if isinstance(country, str) else country:
            if item not in self.countries:
                self.countries.append(item)
        self.validate()

    @property
    @contract(returns="nonblank_text")
    def get_countries(self):
        self.validate()
        return ", ".join(self.countries) or "No countries"


if __name__ == "__main__":
    p = Person("Andrii", 39, 78.3)
    print(p.add_weight(2))
    p.add_country(["Spain", "France", "Brazil"])
    print(p.get_countries)
    for reason, invalid in [
        ("blank name", lambda: Person("", 22, 71)),
        ("zero increment", lambda: p.add_weight(0)),
        ("boolean in list", lambda: p.add_country(["Italy", False])),
        ("empty country", lambda: p.add_country([""])),
    ]:
        try:
            invalid()
        except ContractNotRespected:
            print("Rejected:", reason)
        else:
            raise AssertionError(reason)
