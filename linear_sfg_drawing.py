import networkx as nx
# import matplotlib.pyplot as plt
import sympy
import dot2tex
from subprocess import run
from .drawing_functions import adjust_for_publisher_style
# from numpy import isclose

components = {'V','E','H','C','R','D','M','L','F','G','I'}
controlled_source_components = {'E','H','F','G'}

# To reduce floating-point precision. See: https://stackoverflow.com/a/60284977
def printM(expr, num_digits):
     return expr.xreplace({n.evalf() : n if type(n)==int else sympy.Float(n, num_digits) for n in expr.atoms(sympy.Number)})

def poly_canonical(
    expr,
    round_off = False,
    symbol_equivalences = None,
    symbol_limits = None,
    symbol_values = None,
    limit_at_intermediate = False
):
    if symbol_equivalences != None:
        expr = expr.subs(symbol_equivalences)
    expr_simple = expr.factor()
    if symbol_limits != None:
        for symbol in symbol_limits:
            if limit_at_intermediate:
                num, den = sympy.fraction(expr_simple)
                if den != 1 and len(den.free_symbols) != 0:
                    coeff = sympy.poly(den,symbol).LC()
                    monom = sympy.poly(den,symbol).LM()
                    den = coeff*monom.as_expr()
                if num != 1 and len(num.free_symbols) != 0:
                    coeff = sympy.poly(num,symbol).LC()
                    monom = sympy.poly(num,symbol).LM()
                    num = coeff*monom.as_expr()
                expr_simple = num/den
            else:
                expr_simple = sympy.limit(expr_simple,symbol,symbol_limits[symbol])
    if symbol_values != None:
        expr_simple = expr_simple.subs(symbol_values)
    num, den = sympy.fraction(expr_simple)
    if den == 1:
        return expr_simple
    if isinstance(den,(sympy.Integer,sympy.Float)):
        scale = den
    else:
        s = sympy.symbols('s')
        if limit_at_intermediate:
            scale = sympy.poly(den,s).LC()
        else:
            scale = sympy.poly(den).LC()
        # num = num/scale
        num = sympy.poly(num/scale,s)
        # den = den/scale
        den = sympy.poly(den/scale,s)
    if round_off:
        return (num/den).evalf(round_off)
        # return (num.expand()/den.expand()).evalf(round_off)
    else:
        return num/den
        # return num.expand()/den.expand()

def set_edge_labels(
    SFG,
    symbol_equivalences = None,
    symbol_limits = None,
    symbol_values = None,
    system_to_canonical = False,
    round_off = 3,
    limit_at_intermediate = False,
):
    edge_variables = nx.get_edge_attributes(SFG,'gain')
    edge_labels = dict()
    for edge_key in edge_variables:
        gain = edge_variables[edge_key]
        if hasattr(gain, "free_symbols"): # If function is a sympy object
            # label = f"${sympy.latex(printM(gain,3))}$"
            expression = poly_canonical(
                gain,
                round_off = round_off,
                symbol_equivalences = symbol_equivalences,
                symbol_limits = symbol_limits,
                symbol_values = symbol_values,
                limit_at_intermediate = limit_at_intermediate
            )
            label = f"${sympy.latex(expression,order='grlex',min=-4,max=4)}$"
            if not system_to_canonical:
                # for symbol in gain.free_symbols:
                for symbol in expression.free_symbols:
                    if isinstance(symbol,sympy.core.symbol.Symbol):
                        if symbol.name[0].upper() in components.union({'A'}): # A is for opamps
                            new_symbol_name = symbol.name[:1] + '_{' + symbol.name[1:] + '}'
                            # label = label.replace(symbol.name,new_symbol_name)
                            label = label.replace(sympy.latex(symbol),new_symbol_name)
            edge_labels[edge_key] = {'label': label}
        elif isinstance(gain,int) or isinstance(gain,float):
            edge_labels[edge_key] = {'label': gain}
        else:
            raise Exception(f"No label could be assigned to edge: {edge_key}")
    nx.set_edge_attributes(SFG,edge_labels)
    return

def set_node_labels(
    SFG:nx.MultiDiGraph,
    system_to_canonical = False,
    io_nodes = None
):
    node_labels = dict()
    if system_to_canonical:
        for node_key in SFG.nodes():
            node_name = str(node_key)
            # if node_name in io_nodes:
            n_underscore = node_name.count('_')
            if n_underscore:
                node_name = node_name.replace('_','_{')
                node_name = node_name + '}'*n_underscore
                node_labels[node_key] = {'label':f'${node_name}$'}
            else:
                node_labels[node_key] = {'label':node_name}
    else:
        for node_key in SFG.nodes():
            symbol_name = str(node_key)
            if symbol_name[0] in {'-','('}:
                underscore_position = 4
            else:
                underscore_position = 3
            is_controlling_node = symbol_name[-4:] == 'ctrl'
            if is_controlling_node:
                symbol_name = symbol_name[:-5]
            symbol_name = symbol_name[:underscore_position] + '_' + symbol_name[underscore_position:]
            symbol_name = symbol_name.replace('_','_{')
            symbol_name = symbol_name + '}}'
            if is_controlling_node:
                symbol_name = symbol_name + '^{\\text{(ctrl)}}'
            node_labels[node_key] = {'label':f'${symbol_name}$'}

    nx.set_node_attributes(SFG,node_labels)

def del_unnecessary_attributes(SFG):
    for _, _, data in SFG.edges(data=True):
        data.pop('variable', None)
    for _, data in SFG.nodes(data=True):
        data.pop('fun', None)

def draw_linear_sfg(
    SFG_original,
    filename = 'default_filename',
    symbol_equivalences = None,
    symbol_limits = None,
    symbol_values = None,
    system_to_canonical = False,
    io_nodes = None,
    round_off = 3,
    pos = None,
    edge_pos = None,
    limit_at_intermediate = False
):
    SFG = SFG_original.copy() # Make a copy since this function changes the SFG
    set_edge_labels(
        SFG,
        symbol_equivalences = symbol_equivalences,
        symbol_limits = symbol_limits,
        symbol_values = symbol_values,
        system_to_canonical = system_to_canonical,
        round_off = round_off,
        limit_at_intermediate = limit_at_intermediate
    )
    set_node_labels(
        SFG,
        system_to_canonical = system_to_canonical,
        io_nodes = io_nodes
    )
    del_unnecessary_attributes(SFG)
    progoptions = ''
    if pos != None:
        nx.set_node_attributes(SFG,pos,'pos')
        progoptions = '-n2'
    if edge_pos != None:
        nx.set_edge_attributes(SFG,edge_pos,'pos')

    p = nx.drawing.nx_pydot.to_pydot(SFG)
    # print(help(p.write))
    # print(p.to_string())
    adjust_for_publisher_style(p,nx_nodesize=500,for_dot2tex=True)
    texcode = dot2tex.dot2tex(
        p.to_string(),
        format='tikz',
        texmode='raw',
        crop=True,
        tikzedgelabels=True,
        prog='neato',
        progoptions=progoptions,
        nodeoptions='every node/.style={fill={rgb,1:red,0.8;green,0.8;blue,0.8},draw={rgb,1:red,0.8;green,0.8;blue,0.8},inner sep=0pt}',
        edgeoptions='every node/.style={fill=white,inner sep=2pt}'
    )
    with open(f'{filename}.tex', 'w') as f:
        f.write(texcode)
    run(f'pdflatex ./{filename}.tex')

def print_tf(
    SFG,
    round_off = False,
    symbol_equivalences = None,
    symbol_limits = None,
    symbol_values = None,
    limit_at_intermediate = False
):
    gain = list(SFG.edges(data=True))[0][2]['gain']
    expression = poly_canonical(
        gain,
        round_off = round_off,
        symbol_equivalences = symbol_equivalences,
        symbol_limits = symbol_limits,
        symbol_values = symbol_values,
        limit_at_intermediate = limit_at_intermediate
    )
    print(expression)