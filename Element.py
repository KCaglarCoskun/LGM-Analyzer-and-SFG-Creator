import sympy

class Element:
    def __init__(self,name):
        self.voltage_variable = sympy.symbols(f'V_{name}')
        self.current_variable = sympy.symbols(f'I_{name}')
        self.voltage_variable = variable(f'V_{name}')
        self.current_variable = variable(f'I_{name}')
        self.element_parameter = sympy.symbols(name)

    def get_function(self,is_in_normal_tree):
        if is_in_normal_tree:
            return self.function_in_normal_tree
        else: return self.function_in_tree_links
    
    def get_variable(self,variable_type):
        if variable_type == 'Voltage':
            return self.voltage_variable
        elif variable_type == 'Current':
            return self.current_variable

class IndependentSourceElement(Element):
    def __init__(self,name):
        super().__init__(name)
        self.function_in_normal_tree = None
        self.function_in_tree_links = None

class VCVS(Element): # Voltage Controlled Voltage Source (E)
    def __init__(self,name):
        super().__init__(name)
        self.function_in_normal_tree = 'sum'
    
    def set_summation_node(self,summation_node):
        self.summation_node = summation_node
    
    def get_summation_node(self):
        return self.summation_node

class VCCS(Element): # Voltage Controlled Current Source (G)
    def __init__(self,name):
        super().__init__(name)
        self.function_in_tree_links = 'sum'
    
    def set_summation_node(self,summation_node):
        self.summation_node = summation_node
    
    def get_summation_node(self):
        return self.summation_node

class Capacitor(Element):
    def __init__(self,name):
        super().__init__(name)
        t = sympy.symbols('t')
        input_variable_1 = sympy.symbols(f'x_1')
        self.function_in_normal_tree = sympy.Integral(input_variable_1/self.element_parameter,t)

class Inductor(Element):
    def __init__(self,name):
        super().__init__(name)
        t = sympy.symbols('t')
        input_variable_1 = sympy.symbols(f'x_1')
        self.function_in_tree_links = sympy.Integral(input_variable_1/self.element_parameter,t)

class Resistor(Element):
    def __init__(self,name):
        super().__init__(name)
        input_variable_1 = sympy.symbols(f'x_1')
        self.function_in_normal_tree = self.element_parameter*input_variable_1
        self.function_in_tree_links = input_variable_1/self.element_parameter

class Diode(Element):
    def __init__(self,name,model_information):
        super().__init__(name)
        # self.model_information = model_information
        V_T = 26E-3
        IS = model_information['IS']
        nV_T = V_T*model_information['N']
        input_variable_1 = sympy.symbols(f'x_1')
        self.function_in_normal_tree = nV_T*sympy.log(input_variable_1/IS + 1)
        self.function_in_tree_links = IS*(sympy.E**(input_variable_1/nV_T)-1)

class Mosfet(Element):
    def __init__(self,name):
        super().__init__(name)
        self.function_in_normal_tree = None
        self.function_in_tree_links = None

class variable(sympy.Symbol):
    # sympy.Symbol objects don't have an __init__ but a __new__. Therefore,
    # I don't need to call super().__init__(name). Also, the definition of 
    # __new__ forces me to add name to argument list even though I don't use it.
    def __init__(self,name):
        self.destiantion_nodes = set()
        self.minus_1_variable = None
    
    def get_destination_nodes(self):
        return self.destiantion_nodes
    
    def add_to_destination_nodes(self,node):
        self.destiantion_nodes.add(node)
    
    def set_minus_1_variable(self,minus_1_variable):
        self.minus_1_variable = minus_1_variable
    
    def get_minus_1_variable(self):
        return self.minus_1_variable

class node():
    def __init__(self,node_type):
        self.node_type = node_type
    def set_outgoing_variable(self,variable):
        self.outgoing_variable = variable
    def get_outgoing_variable(self):
        return self.outgoing_variable
    pass