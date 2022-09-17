# from xml.sax.xmlreader import AttributesImpl
import networkx as nx
from .drawing_functions import adjust_for_publisher_style

def draw_normal_tree(
    normal_tree,
    cmg,
    pos=None,
    label_position='on_line',
    publisher = "None",
    label_dist_dict = None,
    font_size = 10,
    nx_nodesize = 300
):
    emph_normal_tree_edges(cmg,normal_tree)
    if label_position == 'on_line':
        label_to_headlabel(cmg, label_dist_dict = label_dist_dict, headlabel_font_size = font_size)

    # Remove edge weights
    for _, _, data in cmg.edges(data=True):
        if 'weight' in data:
            del data['weight']
        
    if pos != None:
        nx.set_node_attributes(cmg,pos,'pos')
    p = nx.drawing.nx_pydot.to_pydot(cmg)
    p.obj_dict['attributes']['splines'] = 'true'
    p.obj_dict['attributes']['sep'] = 100
    adjust_for_publisher_style(
        p,
        nx_nodesize = nx_nodesize,
        publisher = publisher,
        font_size = font_size
    )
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

def label_to_headlabel(graph, label_dist_dict = None, nx_noderadius_in_pt = None, headlabel_font_size = '10pt'):
    edge_list = list(graph.edges(data=True,keys=True))
    for node1, node2, key, atts in edge_list:
        element_label = atts['label']
        del graph[node1][node2][key]['label']
        graph[node1][node2][key]['labelfontsize'] = int(headlabel_font_size[:headlabel_font_size.index('p')])
        graph[node1][node2][key]['headlabel'] = f"""<
<table border="0" cellborder="0">
    <tr>
        <td bgcolor="white" style="rounded" >{element_label}</td>
    </tr>
</table>>"""
        # <td bgcolor="white" style="rounded" cellpadding="1">{element_name}</td>
    # For adjusting position of edge labels in graphviz. For details see:
    # https://www.graphviz.org/docs/attrs/labeldistance/
    # https://www.graphviz.org/docs/attrs/labelangle/
    nx.set_edge_attributes(graph,0,'labelangle')
    if label_dist_dict != None:
        nx.set_edge_attributes(graph,label_dist_dict,'labeldistance')
    else:
        label_dist_in_cm = 1.5
        label_dist_in_pt = 28.346*label_dist_in_cm
        label_dist_multiplicative_factor = label_dist_in_pt/10
        nx.set_edge_attributes(graph,label_dist_multiplicative_factor,'labeldistance')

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