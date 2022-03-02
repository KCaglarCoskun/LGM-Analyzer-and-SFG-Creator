import networkx as nx
import sympy
from . import Element

def add_minus_1_node(SFG,node,plus_1_variable):
    if plus_1_variable.get_minus_1_variable() == None:
        minus_1_node = Element.node('Minus 1')
        input_variable_1 = sympy.symbols(f'x_1')
        minus_1_function = -input_variable_1
        plus_1_variable.add_to_destination_nodes(minus_1_node)
        minus_1_variable = Element.variable(f'-{plus_1_variable.name}')
        # Add source and destination for - variables
        minus_1_node.set_outgoing_variable(minus_1_variable)
        SFG.add_node(minus_1_node,fun=minus_1_function)
        plus_1_variable.set_minus_1_variable(minus_1_variable)
    else:
        minus_1_variable = plus_1_variable.get_minus_1_variable()
    minus_1_variable.add_to_destination_nodes(node)

def get_sfg(cct, cmg: nx.MultiGraph, normal_tree: nx.Graph, element_models):
    SFG = nx.MultiDiGraph()
    components_with_reverse_voltage_current_orientation = {'V'}
    source_components = {'V','E','H','F','G','I'}
    independent_source_components = {'V','I'}
    voltage_controlled_source_components = {'E','G'}
    # implemented_components = {'V','E','C','R','D','L','I'}
    implemented_components = {'V','C','R','D','L','I'}
    not_expected_on_normal_tree = {'L','I'}
    not_expected_on_tree_links = {'V','E','C'}
    element_names_in_normal_tree = {edge[2]['name'] for edge in normal_tree.edges(data=True)}
    element_names_in_tree_links = {edge[2]['name']
                                   for edge in cmg.edges(data=True)
                                   if edge[2]['name'] not in element_names_in_normal_tree}

    element_of_element_cct = dict()
    voltage_controlled_element_ccts = set()

    # The following multigraph is used to find cycles for KVL equations.
    multi_normal_tree = nx.MultiGraph(normal_tree)

    # The following multigraph is used to find cutsets for KCL equations.
    normal_tree_for_KCL = normal_tree.copy()

    voltage_orientation_of_element = dict()
    # Get orientation of elements
    for cmg_edge in cmg.edges:
        name = cmg.edges[cmg_edge]['name']
        element_cct = cct.elements[name]
        edge = (element_cct.nodes[0].rootname,element_cct.nodes[1].rootname)
        voltage_orientation_of_element[name] = edge
    
    get_model_information, get_model_name = element_models

    # Add nodes
    for cmg_edge in cmg.edges:
        name = cmg.edges[cmg_edge]['name']
        element_cct = cct.elements[name]
        component = element_cct.classname
        # if component not in implemented_components:
        #     # raise Exception(f"Component {component} not implemented")
        #     continue
        if component in independent_source_components:
            element = Element.IndependentSourceElement(name)
        elif component == "E":
            element = Element.VCVS(name)
        elif component == "C":
            element = Element.Capacitor(name)
        elif component == "R":
            element = Element.Resistor(name)
        elif component == "D":
            model_information = get_model_information[get_model_name[name]]
            element = Element.Diode(name,model_information)
        elif component == "M":
            element = Element.Mosfet(name)
        elif component == "L":
            element = Element.Inductor(name)
        elif component == "G":
            element = Element.VCCS(name)
        element_of_element_cct[element_cct] = element
        node = Element.node('Elemental')

        is_in_normal_tree = name in element_names_in_normal_tree

        # Add nodes for elemental equations
        if is_in_normal_tree:
            primary_variable = element.get_variable('Voltage')
            secondary_variable = element.get_variable('Current')
        else:
            primary_variable = element.get_variable('Current')
            secondary_variable = element.get_variable('Voltage')
        node.set_outgoing_variable(primary_variable)

        if component not in source_components:
            secondary_variable.add_to_destination_nodes(node)
        
        # Raise exception for nonimplemented situations
        if is_in_normal_tree and (component in not_expected_on_normal_tree):
            raise Exception(f"Component {component} not expected on normal tree")
        elif (not is_in_normal_tree) and (component in not_expected_on_tree_links):
            raise Exception(f"Component {component} not expected on tree links")

        function = element.get_function(is_in_normal_tree)
        SFG.add_node(node,fun=function)

        if component in voltage_controlled_source_components:
            element.set_summation_node(node)
            voltage_controlled_element_ccts.add(element_cct)

    for element_cct in voltage_controlled_element_ccts:
        element = element_of_element_cct[element_cct]
        node = element.get_summation_node()
        controlling_nodes = element_cct.nodenames[2:]
        path = list(nx.all_simple_paths(normal_tree, source=controlling_nodes[0], target=controlling_nodes[1]))[0]
        for i, first_node in enumerate(path[:-1]):
            second_node = path[i+1]
            e_edge = (first_node, second_node)
            e_name = normal_tree.edges[e_edge]['name']
            e_element_cct = cct.elements[e_name]
            e_element = element_of_element_cct[e_element_cct]
            e_voltage_variable = e_element.get_variable('Voltage')
            if e_edge == voltage_orientation_of_element[e_name]:
            # Add destinations for positive voltage variables
                e_voltage_variable.add_to_destination_nodes(node)
            else:
            # Add nodes and edges for negative voltage variables
                add_minus_1_node(SFG,node,e_voltage_variable)

    for cmg_edge in cmg.edges:
        name = cmg.edges[cmg_edge]['name']
        oriented_edge = voltage_orientation_of_element[name]
        element_cct = cct.elements[name]
        element = element_of_element_cct[element_cct]
        component = element_cct.classname
        if component in source_components:
            continue
        if component not in implemented_components:
            # raise Exception(f"Component {component} not implemented")
            continue
        is_in_normal_tree = name in element_names_in_normal_tree
        # Add nodes for compatibility equations (KVL)
        if not is_in_normal_tree:
            secondary_variable = element.get_variable('Voltage')
            kvl_function = "sum"
            kvl_node = Element.node('KVL')
            kvl_node.set_outgoing_variable(secondary_variable)
            SFG.add_node(kvl_node,fun=kvl_function)
            # Find edges in cycle
            ## Add edge to normal tree
            multi_normal_tree.add_edge(*oriented_edge)
            ## Get cycle with orientations
            cycle = nx.find_cycle(multi_normal_tree, source=(*oriented_edge,1))
            ## Revert normal tree back to original form
            try:
                multi_normal_tree.remove_edge(*oriented_edge,key=1)
            except:
                multi_normal_tree.remove_edge(*oriented_edge,key=0)
            for cycle_element_edge in cycle[0:-1]:
                cycle_element_name = multi_normal_tree.edges[cycle_element_edge]['name']
                cycle_element_cct = cct.elements[cycle_element_name]
                cycle_element = element_of_element_cct[cycle_element_cct]
                cycle_voltage_variable = cycle_element.get_variable('Voltage')
                if cycle_element_edge[0:2] == voltage_orientation_of_element[cycle_element_name]:
                # Add destinations for positive voltage variables
                    cycle_voltage_variable.add_to_destination_nodes(kvl_node)
                else:
                # Add nodes and edges for negative voltage variables
                    add_minus_1_node(SFG,kvl_node,cycle_voltage_variable)
                    
        # Add nodes for continuity equations (KCL)
        else: # if is_in_normal_tree:
            secondary_variable = element.get_variable('Current')
            kcl_function = "sum"
            kcl_node = Element.node('KCL')
            kcl_node.set_outgoing_variable(secondary_variable)
            SFG.add_node(kcl_node,fun=kcl_function)
            
            # remove main edge from normal tree
            normal_tree_for_KCL.remove_edge(*cmg_edge[0:2])
            # find the 2 groups of connected nodes as positive side and negative side
            positive_side_nodes = nx.node_connected_component(normal_tree_for_KCL, oriented_edge[0])
            negative_side_nodes = nx.node_connected_component(normal_tree_for_KCL, oriented_edge[1])
            # find elements between the two sides
            positive_current_elements = []
            negative_current_elements = []

            for kcl_element_name in element_names_in_tree_links:
                kcl_element_edge = voltage_orientation_of_element[kcl_element_name]
                kcl_element = cct.elements[kcl_element_name]
                kcl_component = kcl_element.classname
                if kcl_element_edge[0] in positive_side_nodes and kcl_element_edge[1] in negative_side_nodes:
                    same_orientation = True
                elif kcl_element_edge[0] in negative_side_nodes and kcl_element_edge[1] in positive_side_nodes:
                    same_orientation = False
                else:
                    continue
                if kcl_component in components_with_reverse_voltage_current_orientation:
                    same_orientation = not same_orientation
                if same_orientation:
                    negative_current_elements.append(kcl_element_name)
                else:
                    positive_current_elements.append(kcl_element_name)

            # Add destinations for positive current variables
            for positive_current_element_name in positive_current_elements:
                positive_current_element_cct = cct.elements[positive_current_element_name]
                positive_current_element = element_of_element_cct[positive_current_element_cct]
                positive_current_variable = positive_current_element.get_variable('Current')
                positive_current_variable.add_to_destination_nodes(kcl_node)
                
            # Add nodes and edges for negative current variables
            for negative_current_element_name in negative_current_elements:
                negative_current_element_cct = cct.elements[negative_current_element_name]
                negative_current_element = element_of_element_cct[negative_current_element_cct]
                negative_current_variable = negative_current_element.get_variable('Current')
                add_minus_1_node(SFG,kcl_node,negative_current_variable)

            normal_tree_for_KCL.add_edge(*cmg_edge[0:2])
    
    # Add edges
    for source in SFG.nodes():
        variable = source.get_outgoing_variable()
        if variable.name == 'I_D4':
            pass
        for destination in variable.get_destination_nodes():
            SFG.add_edge(source,destination,variable=variable)

    return SFG