import json

d = json.load(open("reports/research/qdl-c/qdl_c_resultados.json"))
total_promissoras = 0
total_exploratorias = 0
total_descartadas = 0
for ativo, ra in d["resultados"].items():
    if "erro" in ra:
        print(ativo, "ERRO", ra["erro"])
        continue
    for hid, rh in ra.get("hipoteses", {}).items():
        cls = rh["classificacao"]
        if cls == "PROMISSORA":
            total_promissoras += 1
        elif cls == "EXPLORATORIA":
            total_exploratorias += 1
        else:
            total_descartadas += 1
        print(
            f"{ativo:8s} {hid:8s} {cls:15s} "
            f"filtro={rh['passou_filtro']}/3 vs_bh={rh['n_positivos_vs_bh']}/3 "
            f"| {rh['descricao'][:55]}"
        )
print(
    f"\nTotais: PROMISSORA={total_promissoras} "
    f"EXPLORATORIA={total_exploratorias} DESCARTADA={total_descartadas}"
)
