import networkx as nx
import matplotlib.pyplot as plt
import sympy
import dot2tex

# To reduce floating-point precision. See: https://stackoverflow.com/a/60284977
def printM(expr, num_digits):
     return expr.xreplace({n.evalf() : n if type(n)==int else sympy.Float(n, num_digits) for n in expr.atoms(sympy.Number)})

def set_edge_labels(SFG):
    edge_variables = nx.get_edge_attributes(SFG,'variable')
    edge_labels = dict()
    for edge_key in edge_variables:
        symbol = edge_variables[edge_key]
        symbol_name = str(symbol)
        if symbol_name[0] == "-":
            underscore_position = 4
        else:
            underscore_position = 3
        symbol_name = symbol_name[:underscore_position] + "_" + symbol_name[underscore_position:]
        symbol_name = symbol_name.replace("_","_{")
        symbol_name = symbol_name + "}}"
        edge_labels[edge_key] = {"label":f"${symbol_name}$"}
    nx.set_edge_attributes(SFG,edge_labels)
    return

def set_node_labels(SFG:nx.MultiDiGraph):
    components = {'V','E','H','C','R','D','M','L','F','G','I'}
    node_functions = nx.get_node_attributes(SFG,'fun')
    node_labels = dict()
    for node_key in node_functions:
        function = node_functions[node_key]
        if function == None:
            node_labels[node_key] = {"label":"input"}
        elif function == "sum":
            node_labels[node_key] = {"label":r"$\sum$"}
        elif hasattr(function, "free_symbols"): # If function is a sympy object
            new_function = function.copy()
            for symbol in function.free_symbols:
                if isinstance(symbol,sympy.core.symbol.Symbol):
                    if symbol.name[0] in components:
                        new_name = symbol.name[:1] + "_" + symbol.name[1:]
                        new_symbol = sympy.symbols(new_name)
                        new_function = new_function.subs(symbol,new_symbol)
            node_labels[node_key] = {"label":f"${sympy.latex(printM(new_function,3))}$"}
        else:
            raise Exception(f"No label could be assigned to node: {node_key}")
    nx.set_node_attributes(SFG,node_labels)

def del_unnecessary_attributes(SFG):
    for _, _, data in SFG.edges(data=True):
        data.pop('variable', None)
    for _, data in SFG.nodes(data=True):
        data.pop('fun', None)

def draw_sfg(SFG):
    set_edge_labels(SFG)
    set_node_labels(SFG)
    del_unnecessary_attributes(SFG)
    p = nx.drawing.nx_pydot.to_pydot(SFG)
    # print(help(p.write))
    # p.write_png('sfg.png')
    texcode = dot2tex.dot2tex(p.to_string(),format='tikz',texmode='raw',crop=True,tikzedgelabels=True,edgeoptions="every node/.style={fill=white}")
    # texcode = dot2tex.dot2tex(p.to_string(),format='tikz',texmode='math')
    with open("test.tex", "w") as f:
        f.write(texcode)