from tools.doc_tools import buscar_en_documentos
from tools.web_tools import buscar_en_web
from tools.loyverse_tools import consultar_loyverse_pos


def main():
    print("=== 1. TEST TOOL DOCUMENTOS ===")
    print(buscar_en_documentos.invoke({"consulta": "propuesta de valor de Kremmo Ice Cream"})[:500])

    print("\n=== 2. TEST TOOL LOYVERSE POS ===")
    print(consultar_loyverse_pos.invoke({"consulta_tipo": "resumen_ventas", "periodo": "ayer"}))
    print()
    print(consultar_loyverse_pos.invoke({"consulta_tipo": "top_vendidos", "periodo": "mes", "limite": 5}))
    print()
    print(consultar_loyverse_pos.invoke({"consulta_tipo": "bajo_inventario", "limite": 5}))

    print("\n=== 3. TEST TOOL WEB (TAVILY) ===")
    print(buscar_en_web.invoke({"consulta": "tendencias consumo helado artesanal Colombia"})[:500])


if __name__ == "__main__":
    main()