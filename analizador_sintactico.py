"""Act. 3 · Analizador sintáctico de expresiones (Autómatas I).

Gramática:
    sentencia → ID = expr | expr
    expr      → term ((+|-) term)*
    term      → factor ((*|/) factor)*
    factor    → NUM | ID | ( expr ) | - factor

Uso:  python analizador_sintactico.py
Comandos: historial | reporte | salir
"""
import re
from datetime import datetime

TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|([A-Za-z_]\w*)|(.))")
SIMBOLOS = {"+": "OP", "-": "OP", "*": "OP", "/": "OP", "=": "ASSIGN", "(": "LPAREN", ")": "RPAREN"}
REGLA_FACTOR = "factor → NUM | ID | ( expr ) | - factor"


class ErrorSintactico(Exception):
    def __init__(self, col, mensaje, esperado, regla, encontrado):
        super().__init__(mensaje)
        self.col, self.mensaje, self.esperado, self.regla, self.encontrado = col, mensaje, esperado, regla, encontrado


def lexer(texto):
    tokens, pos = [], 0
    while pos < len(texto):
        m = TOKEN.match(texto, pos)
        if not m or m.end() == pos:
            break
        num, ident, otro = m.groups()
        col = m.start(m.lastindex)
        if num:
            tokens.append(("NUM", num, col))
        elif ident:
            tokens.append(("ID", ident, col))
        elif otro.strip() == "":
            pass
        elif otro in SIMBOLOS:
            tokens.append((SIMBOLOS[otro], otro, col))
        else:
            raise ErrorSintactico(col, f"El carácter «{otro}» no pertenece al lenguaje.",
                                  "número, identificador, operador, «=» o paréntesis",
                                  "Análisis léxico: token no reconocido", f"«{otro}»")
        pos = m.end()
    return tokens


class Parser:
    def __init__(self, tokens, texto):
        self.t, self.p, self.texto, self.reglas = tokens, 0, texto, []

    def cur(self):
        return self.t[self.p] if self.p < len(self.t) else ("EOF", "", len(self.texto))

    def error(self, msg, esperado, regla):
        tipo, v, col = self.cur()
        raise ErrorSintactico(col, msg, esperado, regla, "el fin de la expresión" if tipo == "EOF" else f"«{v}»")

    def sentencia(self):
        if self.cur()[0] == "ID" and self.p + 1 < len(self.t) and self.t[self.p + 1][0] == "ASSIGN":
            nombre = self.t[self.p][1]
            self.p += 2
            self.reglas.append("sentencia → ID = expr")
            return ("=", ("id", nombre), self.expr())
        self.reglas.append("sentencia → expr")
        return self.expr()

    def expr(self):
        self.reglas.append("expr → term ((+|-) term)*")
        nodo = self.term()
        while self.cur()[0] == "OP" and self.cur()[1] in "+-":
            op = self.t[self.p][1]; self.p += 1
            nodo = (op, nodo, self.term())
        return nodo

    def term(self):
        self.reglas.append("term → factor ((*|/) factor)*")
        nodo = self.factor()
        while self.cur()[0] == "OP" and self.cur()[1] in "*/":
            op = self.t[self.p][1]; self.p += 1
            nodo = (op, nodo, self.factor())
        return nodo

    def factor(self):
        tipo, v, col = self.cur()
        if tipo == "NUM":
            self.p += 1; self.reglas.append(f"factor → NUM «{v}»"); return ("num", v)
        if tipo == "ID":
            self.p += 1; self.reglas.append(f"factor → ID «{v}»"); return ("id", v)
        if tipo == "LPAREN":
            self.p += 1; self.reglas.append("factor → ( expr )")
            nodo = self.expr()
            if self.cur()[0] != "RPAREN":
                self.error(f"Falta cerrar el paréntesis abierto en la columna {col + 1}.", "«)»", "factor → ( expr )")
            self.p += 1
            return ("( )", nodo)
        if tipo == "OP" and v == "-":
            self.p += 1; self.reglas.append("factor → - factor"); return ("neg", self.factor())
        prev = f"Después de «{self.t[self.p - 1][1]}»" if self.p else "Al inicio"
        self.error(f"{prev} se esperaba un operando (número, identificador, «(» o «-»).",
                   "número, identificador, «(» o «-»", REGLA_FACTOR)

    def analizar(self):
        arbol = self.sentencia()
        if self.p < len(self.t):
            tipo = self.cur()[0]
            if tipo == "ASSIGN":
                self.error("El «=» solo puede ir después de un identificador, al inicio.", "fin de la expresión", "sentencia → ID = expr")
            if tipo == "RPAREN":
                self.error("Paréntesis de cierre «)» sin su «(».", "fin de la expresión o un operador", "factor → ( expr )")
            self.error("Se esperaba un operador (+ - * /) o el fin de la expresión.", "un operador o el fin", "expr → term ((+|-) term)*")
        return arbol


def dibujar(n, prefijo="", ultimo=True):
    etiqueta = n[1] if n[0] in ("num", "id") else n[0]
    salida = prefijo + ("└── " if ultimo else "├── ") + str(etiqueta) + "\n"
    hijos = [h for h in n[1:] if isinstance(h, tuple)] if n[0] not in ("num", "id") else []
    for i, h in enumerate(hijos):
        salida += dibujar(h, prefijo + ("    " if ultimo else "│   "), i == len(hijos) - 1)
    return salida


def analizar_expresion(texto):
    r = {"texto": texto, "ok": False, "tokens": [], "reglas": [], "arbol": None, "error": None}
    try:
        r["tokens"] = lexer(texto)
        p = Parser(r["tokens"], texto)
        try:
            r["arbol"] = p.analizar()
            r["ok"] = True
        finally:
            r["reglas"] = p.reglas
    except ErrorSintactico as e:
        r["error"] = e
    return r


def mostrar(r):
    print(f"\nExpresión: {r['texto']}")
    print("Tokens:", " ".join(f"{t}({v})" for t, v, _ in r["tokens"]) or "—")
    if r["ok"]:
        print("Reglas usadas:"); [print("  ", x) for x in r["reglas"]]
        print("Árbol sintáctico:\n" + dibujar(r["arbol"]) + "Resultado: VÁLIDA")
    else:
        e = r["error"]
        print(f"Resultado: INVÁLIDA\n  {r['texto']}\n  {' ' * e.col}^ columna {e.col + 1}")
        print(f"  Qué pasó: {e.mensaje}\n  Se esperaba: {e.esperado}\n  Se encontró: {e.encontrado}\n  Regla incumplida: {e.regla}")


def reporte(resultados):
    ok = sum(r["ok"] for r in resultados)
    txt = [f"REPORTE · {datetime.now():%d/%m/%Y %H:%M}", f"Analizadas: {len(resultados)} | Válidas: {ok} | Inválidas: {len(resultados) - ok}"]
    for i, r in enumerate(resultados, 1):
        estado = "VÁLIDA" if r["ok"] else f"INVÁLIDA (col. {r['error'].col + 1}: {r['error'].mensaje})"
        txt.append(f"[{i}] {r['texto']} → {estado}")
    return "\n".join(txt)


def main():
    historial = []
    print("Analizador sintáctico · escribe una expresión (historial, reporte, salir)")
    while True:
        try:
            linea = input("\n> ").strip()
        except EOFError:
            break
        if linea == "salir":
            break
        if linea == "historial":
            [print(f"{i}. {r['texto']} → {'válida' if r['ok'] else 'inválida'}") for i, r in enumerate(historial, 1)]
        elif linea == "reporte":
            texto = reporte(historial); print(texto)
            open("reporte_analisis.txt", "w", encoding="utf-8").write(texto)
            print("(guardado en reporte_analisis.txt)")
        elif linea:
            r = analizar_expresion(linea); historial.append(r); mostrar(r)


if __name__ == "__main__":
    main()
