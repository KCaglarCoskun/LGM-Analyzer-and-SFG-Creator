import networkx as nx
import sympy
from . import Element

def add_minus_1_node(SFG,node,plus_1_variable):
    if plus_1_variable.minus_1_variable == None:
        minus_1_function = -plus_1_variable
        minus_1_variable = Element.variable(f'-{plus_1_variable.name}')
        minus_1_node = Element.node('Minus 1',minus_1_function,minus_1_variable)
        plus_1_variable.add_to_destination_nodes(minus_1_node)
        minus_1_node.add_incoming_var(plus_1_variable)
        # Add source and destination for - variables
        SFG.add_node(minus_1_node)
        plus_1_variable.minus_1_variable = minus_1_variable
    else:
        minus_1_variable = plus_1_variable.minus_1_variable
    minus_1_variable.add_to_destination_nodes(node)
    node.add_incoming_var(minus_1_variable)

def add_voltage_summation_graph_part(summing_node,nodes_of_voltage,SFG,normal_tree,element_of_element_name,voltage_orientation_of_element):
    path = list(nx.all_simple_paths(normal_tree, source=nodes_of_voltage[0], target=nodes_of_voltage[1]))[0]
    for i in range(len(path)-1):
        e_edge = (path[i], path[i+1])
        e_name = normal_tree.edges[e_edge]['name']
        e_element = element_of_element_name[e_name]
        e_voltage_variable = e_element.voltage_variable
        if e_edge == voltage_orientation_of_element[e_name]:
        # Add destinations for positive voltage variables
            e_voltage_variable.add_to_destination_nodes(summing_node)
            summing_node.add_incoming_var(e_voltage_variable)
        else:
        # Add nodes and edges for negative voltage variables
            add_minus_1_node(SFG,summing_node,e_voltage_variable)

def get_sfg(cct, cmg: nx.MultiGraph, normal_tree: nx.Graph, element_models, output_var,variable_ranges = None):
    SFG = nx.MultiDiGraph()
    components_with_reverse_voltage_current_orientation = {'V'}
    source_components = {'V','E','H','F','G','I'}
    independent_source_components = {'V','I'}
    voltage_controlled_source_components = {'E','G'}
    # implemented_components = {'V','E','C','R','D','M','L','I'}
    implemented_components = {'V','C','R','SBOX','D','M','L','I'}
    not_expected_on_normal_tree = {'I','G'}
    not_expected_on_tree_links = {'V','E'}
    element_names_in_normal_tree = {edge[2]['name'] for edge in normal_tree.edges(data=True)}
    element_names_in_tree_links = {edge[2]['name']
                                   for edge in cmg.edges(data=True)
                                   if edge[2]['name'] not in element_names_in_normal_tree}

    element_of_element_name = dict()
    voltage_controlled_element_ccts = set()
    mosfet_element_ccts = set()
    switch_element_ccts = set()
    
    get_model_information, get_model_name = element_models

    voltage_orientated_edge_of_element = dict()
    # Get orientation of elements
    for name, element_cct in cct.elements.items():
        component = element_cct.classname.upper()
        if component == 'M':
            voltage_orientated_edge_of_element[name] = (element_cct.nodenames[0], element_cct.nodenames[2]) # D, S
        elif component == 'SBOX':
            model_information = get_model_information[get_model_name[name]]
            switch_nodes = model_information[name]
            voltage_orientated_edge_of_element[name] = (switch_nodes['Node 1'],switch_nodes['Node 2'])
        else:
            voltage_orientated_edge_of_element[name] = element_cct.nodenames

    # Add nodes
    for name, element_cct in cct.elements.items():
        component = element_cct.classname.upper()
        is_in_normal_tree = name in element_names_in_normal_tree
        # Raise exception for nonimplemented situations
        if is_in_normal_tree and (component in not_expected_on_normal_tree):
            raise Exception(f"Component {component} not expected on normal tree")
        elif (not is_in_normal_tree) and (component in not_expected_on_tree_links):
            raise Exception(f"Component {component} not expected on tree links")

        if component not in implemented_components:
            # raise Exception(f"Component {component} not implemented")
            continue
        if component in independent_source_components:
            element = Element.IndependentSourceElement(element_cct,is_in_normal_tree,variable_ranges = variable_ranges)
        elif component == 'E':
            element = Element.VCVS(element_cct,is_in_normal_tree,variable_ranges = variable_ranges)
        elif component == 'C':
            element = Element.Capacitor(element_cct,is_in_normal_tree,variable_ranges = variable_ranges)
        elif component == 'R':
            element = Element.Resistor(element_cct,is_in_normal_tree,variable_ranges = variable_ranges)
        elif component == 'SBOX':
            model_information = get_model_information[get_model_name[name]]
            element = Element.Switch(element_cct,is_in_normal_tree,model_information,variable_ranges = variable_ranges)
        elif component == 'D':
            model_information = get_model_information[get_model_name[name]]
            element = Element.Diode(element_cct,is_in_normal_tree,model_information,variable_ranges = variable_ranges)
        elif component == 'M':
            model_information = get_model_information[get_model_name[name]]
            element = Element.Mosfet(element_cct,is_in_normal_tree,model_information,variable_ranges = variable_ranges)
        elif component == 'L':
            element = Element.Inductor(element_cct,is_in_normal_tree,variable_ranges = variable_ranges)
        elif component == 'G':
            element = Element.VCCS(element_cct,is_in_normal_tree,variable_ranges = variable_ranges)
        element_of_element_name[name] = element
        
        element.node.function = element.function
        SFG.add_node(element.node)

        if component in voltage_controlled_source_components:
            voltage_controlled_element_ccts.add(element_cct)

        if component == 'M':
            mosfet_element_ccts.add(element_cct)

        if component == 'SBOX':
            switch_element_ccts.add(element_cct)

    # Get graph structure for control variable of voltage controlled sources
    for element_cct in voltage_controlled_element_ccts:
        element = element_of_element_name[element_cct.name]
        controlling_cct_nodes = element_cct.nodenames[2:]
        add_voltage_summation_graph_part(element.node,controlling_cct_nodes,SFG,normal_tree,element_of_element_name,voltage_orientated_edge_of_element)
        # TODO: Add gain if gain is not 1

    # Get graph structure for gate to source voltage of mosfets
    for element_cct in mosfet_element_ccts:
        # V_GS generation is only necessary if MOSFET is not in normal tree
        if element_cct.name not in element_names_in_normal_tree:
            element = element_of_element_name[element_cct.name]
            vgs_variable = element.gs_voltage_variable
            vgs_node = Element.node('VGS','sum',vgs_variable)
            gate_and_source_nodes = element_cct.nodenames[1:3]
            add_voltage_summation_graph_part(vgs_node,gate_and_source_nodes,SFG,normal_tree,element_of_element_name,voltage_orientated_edge_of_element)
            SFG.add_node(vgs_node)
        
    # Get graph structure for control variable of switches
    for element_cct in switch_element_ccts:
        element = element_of_element_name[element_cct.name]
        ctrl_variable = element.controlling_variable
        Vctrl_node = Element.node('s_Vctrl','sum',ctrl_variable)
        model_information = get_model_information[get_model_name[element_cct.name]]
        switch_nodes = model_information[element_cct.name]
        controlling_cct_nodes = (switch_nodes['Pos input'],switch_nodes['Neg input'])
        add_voltage_summation_graph_part(Vctrl_node,controlling_cct_nodes,SFG,normal_tree,element_of_element_name,voltage_orientated_edge_of_element)
        SFG.add_node(Vctrl_node)

    ### PROCESS KVL AND KCL EQUATIONS ###
    # The following multigraph is used to find cutsets for KCL equations.
    normal_tree_for_KCL = normal_tree.copy()

    for name, element_cct in cct.elements.items():
        oriented_edge = voltage_orientated_edge_of_element[name]
        component = element_cct.classname.upper()
        if component in source_components:
            continue
        if component not in implemented_components:
            # raise Exception(f"Component {component} not implemented")
            continue
        element = element_of_element_name[name]
        is_in_normal_tree = name in element_names_in_normal_tree

        # Add nodes for compatibility equations (KVL)
        if not is_in_normal_tree:
            secondary_variable = element.voltage_variable
            kvl_node = Element.node('KVL','sum',secondary_variable)
            SFG.add_node(kvl_node)
            add_voltage_summation_graph_part(kvl_node,oriented_edge,SFG,normal_tree,element_of_element_name,voltage_orientated_edge_of_element)
                    
        # Add nodes for continuity equations (KCL)
        else: # if is_in_normal_tree:
            secondary_variable = element.current_variable
            kcl_node = Element.node('KCL','sum',secondary_variable)
            SFG.add_node(kcl_node)
            
            # remove main edge from normal tree
            normal_tree_for_KCL.remove_edge(*oriented_edge)
            # find the 2 groups of connected nodes as positive side and negative side
            positive_side_nodes = nx.node_connected_component(normal_tree_for_KCL, oriented_edge[0])
            negative_side_nodes = nx.node_connected_component(normal_tree_for_KCL, oriented_edge[1])
            # find elements between the two sides
            positive_current_elements = []
            negative_current_elements = []

            for kcl_element_name in element_names_in_tree_links:
                kcl_element_edge = voltage_orientated_edge_of_element[kcl_element_name]
                kcl_element_cct = cct.elements[kcl_element_name]
                kcl_element = element_of_element_name[kcl_element_name]
                kcl_component = kcl_element_cct.classname.upper()
                if kcl_element_edge[0] in positive_side_nodes and kcl_element_edge[1] in negative_side_nodes:
                    same_orientation = True
                elif kcl_element_edge[0] in negative_side_nodes and kcl_element_edge[1] in positive_side_nodes:
                    same_orientation = False
                else:
                    continue
                if kcl_component in components_with_reverse_voltage_current_orientation:
                    same_orientation = not same_orientation
                if same_orientation:
                    negative_current_elements.append(kcl_element)
                else:
                    positive_current_elements.append(kcl_element)

            # Add destinations for positive current variables
            for positive_current_element in positive_current_elements:
                positive_current_variable = positive_current_element.current_variable
                positive_current_variable.add_to_destination_nodes(kcl_node)
                kcl_node.add_incoming_var(positive_current_variable)
                
            # Add nodes and edges for negative current variables
            for negative_current_element in negative_current_elements:
                negative_current_variable = negative_current_element.current_variable
                add_minus_1_node(SFG,kcl_node,negative_current_variable)

            normal_tree_for_KCL.add_edge(*oriented_edge)
    
    # Define Output
    element_name, var_type = output_var
    element = element_of_element_name[element_name]
    if var_type == 'Voltage':
        output_var = element.voltage_variable
    elif var_type == 'Current':
        output_var = element.current_variable
    out_node = Element.node('output','output',None)
    output_var.add_to_destination_nodes(out_node)
    SFG.add_node(out_node)

    # Change functions of summation nodes to proper form, x1 + x2 + ...
    for node in SFG.nodes():
        if node.function == 'sum':
            incoming_vars = node.incoming_vars
            function = 0
            for var in incoming_vars:
                function += var
            node.function = function

    # Add edges
    for source in SFG.nodes():
        if source.node_type == 'output': # Output nodes do not have outgoing variables
            break
        variable = source.outgoing_variable
        for destination in variable.destination_nodes:
            SFG.add_edge(source,destination,variable=variable)

    return SFG