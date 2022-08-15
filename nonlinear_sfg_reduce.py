import copy

def merge_parallel(SFG,SFGs):
    edges = list(SFG.edges(keys=True))
    for i_edge, edge in enumerate(edges):
        node1, node2, key = edge
        if key > 0:
            gain = SFG.get_edge_data(*edge)['gain']
            SFG[node1][node2][0]['gain'] += gain
            SFG.remove_edge(*edge)
            SFGs[f'sfg{len(SFG.nodes())}_merge_{len(edges)-i_edge}']=SFG.copy()


def remove_node(SFG,node):
    ## (predecessor_node)---incoming_var--->(node)---outgoing_var--->(successor_node)
    # incoming_var = list(node.incoming_vars.keys())[0]
    outgoing_var = node.outgoing_variable
    successor_nodes = outgoing_var.destination_nodes
    predecessors_and_incoming_vars = [(predecessor,data_dict['variable'])
                        for predecessor, _, data_dict in SFG.in_edges(node,data=True)]
                        # if predecessor != node]
    for successor_node in successor_nodes:
        successor_node.function = successor_node.function.subs(outgoing_var,node.function)
        for predecessor_node, incoming_var in predecessors_and_incoming_vars:
            incoming_var.destination_nodes.remove(node)
            incoming_var.destination_nodes.add(successor_node)
            SFG.add_edge(predecessor_node,successor_node,variable=incoming_var)
    SFG.remove_node(node)

def remove_reflexive(SFG,SFGs):
    edges = list(SFG.edges(keys=True))
    for i_edge, edge in enumerate(edges):
        node1, node2, key = edge
        if node1 == node2:
            gain = SFG.get_edge_data(*edge)['gain']
            predecessor_dict = {predecessor:gain_dict['gain']
                                for predecessor, _, gain_dict in SFG.in_edges(node1,data=True)
                                if predecessor != node1}
            for predecessor in predecessor_dict:
                new_gain = predecessor_dict[predecessor]/(1-gain)
                SFG[predecessor][node1][key]['gain'] = new_gain
            SFG.remove_edge(*edge)
            SFGs[f'sfg{len(SFG.nodes())}_loop_{len(edges)-i_edge}']=SFG.copy()

def reduce_nonlinear_sfg(SFG,SFGs):
    io_nodes = [node for node in SFG.nodes() if node.function in {'input','output'}]
    n_nodes_not_to_remove = len(io_nodes) + 1
    n_nodes_to_remove = len(SFG.nodes()) - n_nodes_not_to_remove
    print(f'\rSimplification progress: 0/{n_nodes_to_remove}',end='')
    # remove_reflexive(SFG,SFGs)
    while len(SFG.nodes()) > n_nodes_not_to_remove:
        if len(SFGs) > 5: #TODO: delete this
            break
        in_degrees = dict(SFG.in_degree())
        out_degrees = dict(SFG.out_degree())
        node_to_edge_numbers = {node:in_degrees[node]*out_degrees[node]
                            for node in SFG.nodes()
                            if node not in io_nodes}
        min_new_edge_number = min(node_to_edge_numbers.values())
        for node in node_to_edge_numbers:
            if node_to_edge_numbers[node] == min_new_edge_number:
                remove_node(SFG,node)
                SFGs.append(copy.deepcopy(SFG))
                # if len(SFG.edges()) > len(set(SFG.edges())): # If multiple edges
                #     merge_parallel(SFG,SFGs)
                # remove_reflexive(SFG,SFGs)
                break
        print(f'\rSimplification progress: {n_nodes_to_remove-len(SFG.nodes())+(n_nodes_not_to_remove)}/{n_nodes_to_remove}  ',end='')
    print('')
    return SFGs

def remove_constant_node(SFGs,SFG,node):
    # (node) --> (child_node)
    SFGs.append(SFG)
    value = node.function
    child_nodes = node.outgoing_variable.destination_nodes.copy()
    for child_node in child_nodes:
        if hasattr(child_node.function, 'free_symbols'): # If function is a sympy object
            child_node.function = child_node.function.subs(node.outgoing_variable,value)
            if isinstance(child_node.function,sympy.Number):
                remove_constant_node(SFGs,SFG,child_node)
        else:
            raise Exception(f'Constant reduction could not be performed for the function: {child_node.function}')
    SFG.remove_node(node)

import networkx as nx
import sympy

def reduce_constant_inputs(SFG):
    SFGs = list()
    nodes = list(SFG.nodes())
    for node in nodes:
        if isinstance(node.function,sympy.Number): # This is true for both sympy numbers and sympy floats
            remove_constant_node(SFGs,SFG,node)
        
            print(f'1 input removed')
    print('')
    return SFGs