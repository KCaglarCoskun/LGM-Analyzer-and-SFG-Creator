import networkx as nx
import matplotlib.pyplot as plt
import sympy
import dot2tex
from subprocess import run
from . import drawing_functions
import numpy as np
from numpy import polynomial as P

# When I use pos_pre to position other graphs, it fails because I copy an SFG
# with deepcopy before adding to the list SFGs. This fixes pos_pre so that the
# nodes and edges point to the objects of the next SFG
def fix_pos_keys(nx_pos_format,SFG):
    for node in SFG.nodes():
        for node2 in list(nx_pos_format.keys()):
            if node.outgoing_variable == node2.outgoing_variable:
                nx_pos_format[node] = nx_pos_format.pop(node2)

def fix_edge_pos_keys(nx_edge_pos_format,SFG):
    for node in SFG.nodes():
        for edge in list(nx_edge_pos_format.keys()):
            new_edge = list(edge)
            for i_node, node2 in enumerate(new_edge[0:2]):
                if node.outgoing_variable == node2.outgoing_variable:
                    new_edge[i_node] = node
            nx_edge_pos_format[tuple(new_edge)] = nx_edge_pos_format.pop(edge)

# To reduce floating-point precision. See: https://stackoverflow.com/a/60284977
def printM(expr, num_digits):
     return expr.xreplace({n.evalf() : n if type(n)==int else sympy.Float(n, num_digits) for n in expr.atoms(sympy.Number)})

def get_label_for_V_and_I_vars(symbol_name : str):
    if symbol_name[0] in {'-','('}:
        underscore_position = 4
    else:
        underscore_position = 3
    symbol_name = symbol_name[:underscore_position] + '_' + symbol_name[underscore_position:]
    n_underscore = symbol_name.count('_')
    symbol_name = symbol_name.replace('_','_{')
    symbol_name = symbol_name + '}'*n_underscore
    return symbol_name

def set_edge_labels(SFG):
    edge_variables = nx.get_edge_attributes(SFG,'variable')
    edge_labels = dict()
    for edge_key in edge_variables:
        symbol = edge_variables[edge_key]
        symbol_name = str(symbol)
        symbol_label = get_label_for_V_and_I_vars(symbol_name)
        if symbol_label.count('_'):
            symbol_label = f'${symbol_label}$'
        edge_labels[edge_key] = {'label':symbol_label}
    nx.set_edge_attributes(SFG,edge_labels)
    return

def set_node_labels(SFG:nx.MultiDiGraph):
    components = {'V','E','H','C','R','D','M','L','F','G','I'}
    node_labels = dict()
    for node in SFG.nodes():
        function = node.function
        if function == 'input':
            node_labels[node] = {'label':'input'}
        elif function == 'output':
            node_labels[node] = {'label':'output'}
        elif isinstance(function,sympy.Number): # This is true for both sympy numbers and sympy floats
            node_labels[node] = {'label':function}
        elif function == 'sum':
            node_labels[node] = {'label':r'$\sum$'}
        elif isinstance(function,sympy.Symbol): #function.name == 'x_1':
            if function.name[0] in {'-','V','I'}:
                symbol_label = get_label_for_V_and_I_vars(function.name)
                symbol_label = f'${symbol_label}$'
            else:
                symbol_label = f'${sympy.latex(function)}$'
            node_labels[node] = {'label':symbol_label}
        elif hasattr(function, 'free_symbols'): # If function is a sympy object
            new_function = function.copy()
            for symbol in function.free_symbols:
                if isinstance(symbol,sympy.core.symbol.Symbol):
                    if symbol.name[0] in {'R','C','L'}:
                        new_name = symbol.name[:1] + '_' + symbol.name[1:]
                        new_symbol = sympy.symbols(new_name)
                        new_function = new_function.subs(symbol,new_symbol)
                    elif symbol.name[0] in {'-','V','I'}:
                        new_name = get_label_for_V_and_I_vars(symbol.name)
                        new_symbol = sympy.symbols(new_name)
                        new_function = new_function.subs(symbol,new_symbol)
            latex_string = f'${sympy.latex(printM(new_function,3))}$'
            latex_string = latex_string.replace(r'\frac{',r'\Dfrac{')
            latex_string = latex_string.replace('\\:','\\,')
            node_labels[node] = {'label':latex_string}
        elif isinstance(function,P.Legendre):
            polynomial_order = len(function.coef)
            leg_norms = np.array([np.sqrt(2/(2*n+1)) for n in range(polynomial_order)]) # Used to make Legendre polynomials orthonormal
            normalized_coefs = leg_norms * function.coef
            max_coef = max(abs(normalized_coefs))
            if abs(normalized_coefs[0]) >= 1:
                label = f'{normalized_coefs[0]:.2g}L_{{0}}(x)'
            else:
                label = f'{sympy.latex(sympy.Float(normalized_coefs[0], 2))}L_{{0}}(x)'
            for deg, coef in enumerate(normalized_coefs[1:]):
                if abs(coef) > 0.01*max_coef:
                    if abs(coef) >= 1:
                        label += f'{coef:+.2g}L_{{{deg+1}}}(x)'
                    else:
                        if coef >= 0:
                            label += f'+{sympy.latex(sympy.Float(coef, 2))}L_{{{deg+1}}}(x)'
                        else:
                            label += f'{sympy.latex(sympy.Float(coef, 2))}L_{{{deg+1}}}(x)'
            node_labels[node] = {'label':'$'+label+'$'}
        else:
            raise Exception(f'No label could be assigned for function: {function}')
    nx.set_node_attributes(SFG,node_labels)

def del_unnecessary_attributes(SFG):
    for _, _, data in SFG.edges(data=True):
        data.pop('variable', None)
    for _, data in SFG.nodes(data=True):
        data.pop('fun', None)

def draw_sfg(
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
    limit_at_intermediate = False,
    node_shape = None,
    font_size = r'\normalsize',
):
    node_inner_sep = 0 # in pt
    SFG = SFG_original.copy() # Make a copy since this function changes the SFG
    set_edge_labels(SFG)
    set_node_labels(SFG)
    del_unnecessary_attributes(SFG)
    prog = 'dot'
    progoptions = ''
    if pos != None:
        nx.set_node_attributes(SFG,pos,'pos')
        prog='neato'
        progoptions = '-n2'
    if edge_pos != None:
        nx.set_edge_attributes(SFG,edge_pos,'pos')
    if node_shape != None:
        if node_shape == 'rounded corners':
            nx.set_node_attributes(SFG,'box','shape')
            nx.set_node_attributes(SFG,'rounded corners','style')
            node_inner_sep = 1 # in pt
        else:
            nx.set_node_attributes(SFG,node_shape,'shape')
    p = nx.drawing.nx_pydot.to_pydot(SFG)
    # print(help(p.write))
    # print(p.to_string())
    # texcode = dot2tex.dot2tex(p.to_string(),format='tikz',texmode='raw',crop=True,tikzedgelabels=True,edgeoptions='every node/.style={fill=white}')
    pydot_string = p.to_string().replace('\\\\','\\\\\\\\') # because for some reason dot2tex reduces \\\\ to \\. Might be a bug
    texcode = dot2tex.dot2tex(
        pydot_string,
        format='tikz',
        texmode='raw',
        crop=True,
        tikzedgelabels=True,
        prog=prog,
        progoptions=progoptions,
        nodeoptions='every node/.style={fill={rgb,1:red,0.8;green,0.8;blue,0.8},draw={rgb,1:red,0.8;green,0.8;blue,0.8},' + f'inner sep={node_inner_sep}pt' + '}',
        edgeoptions='every node/.style={fill=white,inner sep=2pt}',
        figpreamble=font_size,
        docpreamble=r'''\newcommand{\Dfrac}[2]{%
  \dfrac{\displaystyle #1}{\displaystyle #2}%
}'''
    )
    with open(f'{filename}.tex', 'w') as f:
        f.write(texcode)
    run(f'pdflatex ./{filename}.tex')

def draw_SFGs_for_inspection(SFGs,filename_prefix = ''):
    # The IEEEtran style usually has a slightly larger width than 8.5, but I
    # wanted to make it robust against column size changes from conference to
    # conference. Thats why I made it slightly smaller. For DATE, 9 cm (3.55 in)
    # is fine. The label sizes extend the given figure size. So I have to modify
    # it incrementally.
    # cm_to_inch = 1/2.54
    cm_to_pt = 28.3465
    figure_size = (20*cm_to_pt,20*cm_to_pt)
    # fig, ax = plt.subplots(1,figsize=figure_size)
    # plt.rcParams['text.usetex'] = True
    # plt.rcParams['font.family'] = 'serif'
    # plt.rcParams['font.serif'] = ['Times New Roman']
    
    SFG_original = SFGs[0].copy()
    set_edge_labels(SFG_original)
    set_node_labels(SFG_original)
    del_unnecessary_attributes(SFG_original)

    # p = nx.drawing.nx_pydot.to_pydot(SFG_original)
    # pos_pre=nx.nx_pydot.graphviz_layout(p)
    # D_bytes = p.create_dot(prog='dot')
    # Unique string decoded from these bytes with the preferred locale encoding
    # D = str(D_bytes, encoding=getpreferredencoding())
    # f = open("demofile3.txt", "w")
    # f.write(D)
    # f = open("demofile3.txt", "r")

    # Graphviz layout fails when nodes are objects. Particularly,
    # this code: nx.nx_pydot.graphviz_layout(SFG_original)
    # gives an error. Therefore I had to make the fix below.
    node_to_label = dict()
    for inode, node in enumerate(SFG_original.nodes()):
        label = f'node_{inode}'
        node_to_label[node] = label
    SFG_labeled = nx.relabel_nodes(SFG_original, node_to_label)
    pos_pre_with_label=nx.nx_pydot.graphviz_layout(SFG_labeled,prog='dot')
    pos_pre = {node:pos_pre_with_label[label] for node, label in node_to_label.items()}

    pos_pre = drawing_functions.normalize_pos(pos_pre)
    pos_pre = drawing_functions.get_position_format(pos_pre.copy(), figure_size = figure_size)

    for i_SFG, SFG in enumerate(SFGs):
        filename = f'{filename_prefix}inspect_sfg_{i_SFG}'
        fix_pos_keys(pos_pre,SFG)
        # fix_edge_pos_keys(nx_edge_pos_format,SFG)
        draw_sfg(
            SFG,
            filename=filename,
            pos=pos_pre,
            round_off=3,
            node_shape='rounded corners',
            font_size=r'\footnotesize'
        )

        # fig.savefig(f"{FG_name}.pdf", bbox_inches='tight',pad_inches=0)
        # fig.savefig(f"inspect_SFG_{i_SFG}.png", bbox_inches='tight',pad_inches=0, dpi=300)
        # ax.cla()