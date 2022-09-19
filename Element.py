import sympy

class Element:
    _s = sympy.symbols('s')

    def __init__(self):
        self.node = node('Elemental',self.function,self.primary_variable,element = self)
        for secondary_variable in self.secondary_variables:
            secondary_variable.add_to_destination_nodes(self.node)
    
    def set_element_parameter(self,element_cct):
        try:
            element_param = element_cct.explicit_args[0]
        except IndexError:
            element_param = element_cct.name
        try:
            self.element_parameter = float(element_param)
        except ValueError:
            self.element_parameter = sympy.symbols(element_param,positive=True)
    
    def set_SISO_variables(self,name,variable_ranges = dict()):
        self.voltage_variable = variable(f'V_{name}',variable_ranges = variable_ranges)
        self.current_variable = variable(f'I_{name}',variable_ranges = variable_ranges)

class SISOElement(Element):
    def __init__(self,is_in_normal_tree):
        # Add nodes for elemental equations
        if is_in_normal_tree:
            self.primary_variable = self.voltage_variable
            self.secondary_variables = {self.current_variable}
        else:
            self.primary_variable = self.current_variable
            self.secondary_variables = {self.voltage_variable}
        super().__init__()

class SourceElement(Element):
    def __init__(self,element_cct,is_in_normal_tree,variable_ranges = dict()):
        super().set_SISO_variables(element_cct.name,variable_ranges = variable_ranges)
        # Add nodes for elemental equations
        if is_in_normal_tree:
            self.primary_variable = self.voltage_variable
        else:
            self.primary_variable = self.current_variable
        if hasattr(self,'controlling_variable'): # Dependent source element
            self.secondary_variables = {self.controlling_variable}
        else: # Independent source element
            self.secondary_variables = set()
        super().__init__()

class IndependentSourceElement(SourceElement):
    def __init__(self,element_cct,is_in_normal_tree,variable_ranges = dict()):
        if is_in_normal_tree:
            if element_cct.Voc.sympy['dc'].is_Number:
                self.function = element_cct.Voc.sympy['dc']
            else:
                self.function = 'input'
        else:
            if element_cct.Isc.sympy['dc'].is_Number:
                self.function = element_cct.Isc.sympy['dc']
            else:
                self.function = 'input'
        super().__init__(element_cct,is_in_normal_tree,variable_ranges = variable_ranges)

class VCVS(SourceElement): # Voltage Controlled Voltage Source (E)
    def __init__(self,element_cct,is_in_normal_tree,variable_ranges = dict()):
        assert is_in_normal_tree, "Voltage sources must be in the normal tree"
        super().set_element_parameter(element_cct)
        self.controlling_variable = variable(f'V_{element_cct.name}_ctrl',variable_ranges = variable_ranges)
        # Only allowed on normal tree
        self.function = 'sum'
        self.linear_gain = self.element_parameter
        super().__init__(element_cct,is_in_normal_tree,variable_ranges = variable_ranges)

class VCCS(SourceElement): # Voltage Controlled Current Source (G)
    def __init__(self,element_cct,is_in_normal_tree,variable_ranges = dict()):
        assert not is_in_normal_tree, "Current sources are not allowed in the normal tree"
        super().set_element_parameter(element_cct)
        self.controlling_variable = variable(f'V_{element_cct.name}_ctrl',variable_ranges = variable_ranges)
        # Only allowed on tree links
        self.function = 'sum'
        self.linear_gain = self.element_parameter
        super().__init__(element_cct,is_in_normal_tree,variable_ranges = variable_ranges)

class Capacitor(SISOElement):
    def __init__(self,element_cct,is_in_normal_tree,variable_ranges = dict()):
        super().set_element_parameter(element_cct)
        super().set_SISO_variables(element_cct.name,variable_ranges = variable_ranges)
        t = sympy.symbols('t')
        if is_in_normal_tree:
            self.function = sympy.Integral(self.current_variable/self.element_parameter,t)
            self.linear_gain = 1/(self.element_parameter*self._s)
        else:
            self.function = sympy.Derivative(self.voltage_variable*self.element_parameter,t)
            self.linear_gain = self.element_parameter*self._s
        super().__init__(is_in_normal_tree)

class Inductor(SISOElement):
    def __init__(self,element_cct,is_in_normal_tree,variable_ranges = dict()):
        super().set_element_parameter(element_cct)
        super().set_SISO_variables(element_cct.name,variable_ranges = variable_ranges)
        t = sympy.symbols('t')
        if is_in_normal_tree:
            self.function = sympy.Derivative(self.current_variable*self.element_parameter,t)
            self.linear_gain = self.element_parameter*self._s
        else:
            self.function = sympy.Integral(self.voltage_variable/self.element_parameter,t)
            self.linear_gain = 1/(self.element_parameter*self._s)
        super().__init__(is_in_normal_tree)

class Resistor(SISOElement):
    def __init__(self,element_cct,is_in_normal_tree,variable_ranges = dict()):
        super().set_element_parameter(element_cct)
        super().set_SISO_variables(element_cct.name,variable_ranges = variable_ranges)
        if is_in_normal_tree:
            self.function = self.element_parameter*self.current_variable
            self.linear_gain = self.element_parameter
        else:
            self.function = self.voltage_variable/self.element_parameter
            self.linear_gain = 1/self.element_parameter
        super().__init__(is_in_normal_tree)

class Diode(SISOElement):
    def __init__(self,element_cct,is_in_normal_tree,model_information,variable_ranges = dict()):
        super().set_SISO_variables(element_cct.name,variable_ranges = variable_ranges)
        V_T = 26E-3
        IS = model_information['IS']
        nV_T = V_T*model_information['N']
        if is_in_normal_tree:
            self.function = nV_T*sympy.log(self.secondary_variable/IS + 1)
        else:
            self.function = IS*(sympy.E**(self.secondary_variable/nV_T)-1)
        super().__init__(is_in_normal_tree)

class Mosfet(Element):
    def __init__(self,element_cct,is_in_normal_tree,model_information,variable_ranges = dict()):
        self.voltage_variable = variable(f'V_{element_cct.name}_DS',variable_ranges = variable_ranges)
        self.current_variable = variable(f'I_{element_cct.name}_DS',variable_ranges = variable_ranges)
        self.gs_voltage_variable = variable(f'V_{element_cct.name}_GS',variable_ranges = variable_ranges)
        # Setting W and L below is a hack. Try to fix this when version 1.5 of lcapy becomes public.
        w = sympy.S(50e-6)
        l = sympy.S(0.5e-6)
        kp = model_information['KP']
        mylambda = model_information['LAMBDA']
        Vth = model_information['VTO']
        if is_in_normal_tree:
            drain_node, gate_node, _ = element_cct.nodenames
            # Supporting MOSFETs without a GD connection on the normal tree is somewhat involved
            # since the primary variable would have to be gs_voltage_variable and that would clash
            # with existing code in sfg.py that generate the gs_voltage as a sum of other voltages.
            assert drain_node == gate_node, "MOSFETs on the normal tree without a gate to drain connection are not supported"
            self.primary_variable = self.voltage_variable
            # self.secondary_variables = {self.current_variable,self.gs_voltage_variable}
            self.secondary_variables = {self.current_variable}
            if model_information['Type'] == 'NMOS':
                self.function = sympy.sqrt((2/kp)*(l/w)*self.current_variable) + Vth
            else:
                self.function = sympy.sqrt((2/kp)*(l/w)*(-self.current_variable)) + Vth
        else:
            self.primary_variable = self.current_variable
            self.secondary_variables = {self.voltage_variable,self.gs_voltage_variable}
            if model_information['Type'] == 'NMOS':
                self.function = (kp/2)*(w/l)*((self.gs_voltage_variable - Vth)**2)*(1 + mylambda * self.voltage_variable)
            else:
                self.function = -(kp/2)*(w/l)*((self.gs_voltage_variable - Vth)**2)*(1 - mylambda * self.voltage_variable)
        super().__init__()

class Switch(Element):
    def __init__(self,element_cct,is_in_normal_tree,model_information,variable_ranges = dict()):
        super().set_SISO_variables(element_cct.name,variable_ranges = variable_ranges)
        self.controlling_variable = variable(f'V_{element_cct.name}_ctrl',variable_ranges = variable_ranges)
        r_on = model_information['Ron']
        r_off = model_information['Roff']
        V_t = model_information['Vt']
        if is_in_normal_tree:
            self.primary_variable = self.voltage_variable
            self.secondary_variables = {self.current_variable,self.controlling_variable}
            self.function = sympy.Piecewise(
                (r_on *self.current_variable, self.controlling_variable >= V_t),
                (r_off*self.current_variable, self.controlling_variable <  V_t)
            )
        else:
            raise NotImplementedError("Support for switches in the tree links is not yet implemented")
        super().__init__()

class variable(sympy.Symbol):
    # sympy.Symbol objects don't have an __init__ but a __new__. Therefore,
    # I don't need to call super().__init__(name). Also, the definition of 
    # __new__ forces me to add name to argument list even if I don't use it.
    def __new__(cls, name, **kwargs):
        a = super().__new__(cls, name, real=True)
        return a

    def __init__(self,name,variable_ranges = dict()):
        self.destination_nodes = set()
        self.minus_1_variable = None
        self.range = variable_ranges.get(name) # Returns None if name is not in dict
    
    def add_to_destination_nodes(self,node):
        self.destination_nodes.add(node)

class node():
    def __init__(self,node_type,node_function,outgoing_variable,element = None):
        self.node_type = node_type
        if node_type == 'Elemental':
            assert element != None, "Elements should be set for Elemental nodes"
            self.element = element
        self.incoming_vars = set()
        self.outgoing_variable = outgoing_variable
        self.function = node_function
    def add_incoming_var(self,incoming_var):
        self.incoming_vars.add(incoming_var)