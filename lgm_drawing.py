# from xml.sax.xmlreader import AttributesImpl
import networkx as nx
from .drawing_functions import adjust_for_chips_journal

def draw_normal_tree(normal_tree,cmg,pos=None,label_position='on_line'):
    if label_position == 'on_line':
        label_to_headlabel(cmg)
    emph_normal_tree_edges(cmg,normal_tree)

    # Remove edge weights
    for _, _, data in cmg.edges(data=True):
        if 'weight' in data:
            del data['weight']
        
    if pos != None:
        nx.set_node_attributes(cmg,pos,'pos')
    p = nx.drawing.nx_pydot.to_pydot(cmg)
    p.obj_dict['attributes']['splines'] = 'true'
    p.obj_dict['attributes']['sep'] = 100
    adjust_for_chips_journal(p)
    if pos == None:
        p.write_pdf('normal_tree.pdf')
    else:
        p.write_pdf('normal_tree.pdf',prog='neato')

def emph_normal_tree_edges(cmg,normal_tree):
    edge_list = list(cmg.edges(data=True,keys=True))
    labels_in_normal_tree = [edge[2]['label'] for edge in normal_tree.edges(data=True)]
    for node1, node2, key, atts in edge_list:
        element_label = atts['label']
        if element_label in labels_in_normal_tree:
            cmg[node1][node2][key]['penwidth'] = 3
        else:
            cmg[node1][node2][key]['penwidth'] = 1

def label_to_headlabel(graph):
    edge_list = list(graph.edges(data=True,keys=True))
    for node1, node2, key, atts in edge_list:
        element_label = atts['label']
        # del graph[node1][node2][key]['label']
        graph[node1][node2][key]['headlabel'] = f"""<
<table border="0" cellborder="0">
    <tr>
        <td bgcolor="white" style="rounded">{element_label}</td>
    </tr>
</table>>"""
        # <td bgcolor="white" style="rounded" cellpadding="1">{element_name}</td>
    nx.set_edge_attributes(graph,2,'labeldistance')
    nx.set_edge_attributes(graph,0,'labelangle')

def draw_circuit(cct):
    cct.draw('schematic.pdf')

# I don't use this anymore. It is a function that transforms the graph such that,
# the graph uses nodes instead of edge labels. If it becomes very difficult to
# adjust edge labels, this is a viable solution, since the graphing algorithms
# work with nodes very well.
# def nodes_for_labels(graph):
#     edge_list = list(graph.edges(data=True,keys=True))
#     for node1, node2, key, atts in edge_list:
#         element_name = atts['name']
#         node_int = f'{node1}{node2}{key}'
#         graph.remove_edge(node1,node2,key)
#         new_edges = [
#             (node1,node_int,{'name':element_name}),
#             (node_int,node2,{'name':element_name})
#         ]
#         graph.add_edges_from(new_edges)
#         graph.nodes[node_int]['label'] = element_name
#     return graph