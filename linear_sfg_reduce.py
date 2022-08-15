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
    predecessor_dict = {predecessor:gain_dict['gain']
                        for predecessor, _, gain_dict in SFG.in_edges(node,data=True)}
    successor_dict = {successor:gain_dict['gain']
                      for _, successor, gain_dict in SFG.out_edges(node,data=True)}
    edge_list = []
    for predecessor in predecessor_dict:
        for successor in successor_dict:
            new_gain = predecessor_dict[predecessor]*successor_dict[successor]
            edge_list.append((predecessor,successor,{'gain': new_gain}))
    SFG.add_edges_from(edge_list)
    SFG.remove_node(node)

def remove_reflexive(SFG,SFGs):
    edges = list(SFG.edges(keys=True))
    for i_edge, edge in enumerate(edges):
        node1, node2, key = edge
        if node1 == node2:
            gain = SFG.get_edge_data(*edge)['gain']
            predecessor_dict = {predecessor:data_dict['gain']
                                for predecessor, _, data_dict in SFG.in_edges(node1,data=True)
                                if predecessor != node1}
            for predecessor in predecessor_dict:
                new_gain = predecessor_dict[predecessor]/(1-gain)
                SFG[predecessor][node1][key]['gain'] = new_gain
            SFG.remove_edge(*edge)
            SFGs[f'sfg{len(SFG.nodes())}_loop_{len(edges)-i_edge}']=SFG.copy()

def reduce_linear_sfg(SFG,input_nodes,output_nodes):
    nInputs = len(input_nodes)
    nOutputs = len(output_nodes)
    nodes_to_remove = len(SFG.nodes()) - (nInputs + nOutputs)
    print(f'\rSimplification progress: 0/{nodes_to_remove}',end='')
    io_nodes = input_nodes.union(output_nodes)
    SFGs = dict()
    SFGs[f"sfg{len(SFG.nodes())}"] = SFG
    reduced_SFG = SFG.copy()
    remove_reflexive(reduced_SFG,SFGs)
    while len(reduced_SFG.nodes()) > nInputs + nOutputs:
        in_degrees = dict(reduced_SFG.in_degree())
        out_degrees = dict(reduced_SFG.out_degree())
        new_edge_numbers = {node:in_degrees[node]*out_degrees[node]
                            for node in in_degrees
                            if str(node) not in io_nodes}
        min_new_edge_number = min(new_edge_numbers.values())
        for node in reduced_SFG.nodes():
            if str(node) in io_nodes: # Do not remove input or output nodes
                continue
            if new_edge_numbers[node] == min_new_edge_number:
                remove_node(reduced_SFG,node)
                SFGs[f"sfg{len(reduced_SFG.nodes())}_original"]=reduced_SFG.copy()
                if len(reduced_SFG.edges()) > len(set(reduced_SFG.edges())): # If multiple edges
                    merge_parallel(reduced_SFG,SFGs)
                remove_reflexive(reduced_SFG,SFGs)
                break
        print(f'\rSimplification progress: {nodes_to_remove-len(reduced_SFG.nodes())+(nInputs + nOutputs)}/{nodes_to_remove}  ',end='')
    print('')
    return SFGs