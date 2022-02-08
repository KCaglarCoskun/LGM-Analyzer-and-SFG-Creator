import networkx as nx
import matplotlib.pyplot as plt
import sympy

def get_labels(SFG):
    edge_labels = nx.get_edge_attributes(SFG,'label')
    edge_keys = edge_labels.keys()
    for edge_key in edge_keys:
        # if hasattr(edge_gains[edge_key],'simplify'):
        edge_labels[edge_key] = f"${sympy.latex(edge_labels[edge_key])}$"
    # edge_labels = dict()
    # for u, v in edge_keys:
    #     edge_labels[(u,v)] = edge_labels[(u,v)]
    return edge_labels

def draw_sfg(SFG):
    SFG = nx.DiGraph(SFG)
    pos=nx.nx_pydot.graphviz_layout(SFG)

    cm = 1/2.54
    fig, ax = plt.subplots(figsize=(30*cm,30*cm))
    plt.rcParams['text.usetex'] = True
    plt.rcParams['font.family'] = 'serif'
    plt.rcParams['font.serif'] = ['Times New Roman']
    # plt.rcParams['text.usetex'] = True
    nx.draw_networkx(SFG,pos,arrowsize=10,with_labels=False,node_size=1000)
    node_labels = nx.get_node_attributes(SFG,'label')
    nx.draw_networkx_labels(SFG,pos,labels=node_labels,font_size=8)

    edge_labels = get_labels(SFG)
    straight_edges = list(SFG.edges())
    straight_edge_labels = {edge: edge_labels[edge] for edge in straight_edges}
    bbox_props = dict(boxstyle='round,pad=0.1,rounding_size=0.5', ec=(1.0, 1.0, 1.0), fc=(1.0, 1.0, 1.0), alpha=1)
    nx.draw_networkx_edge_labels(SFG, pos, ax=ax, edge_labels=straight_edge_labels,font_size=10,font_family='serif',bbox=bbox_props,rotate=False)
    # order_labels = nx.get_edge_attributes(SFG,'order')
    # nx.draw_networkx_edge_labels(SFG,pos,edge_labels=order_labels,label_pos=0.3,font_size=10,bbox=bbox_props,rotate=False)

    # plt.axis('off')
    fig.savefig('sfg.pdf',bbox_inches="tight",pad_inches=0)