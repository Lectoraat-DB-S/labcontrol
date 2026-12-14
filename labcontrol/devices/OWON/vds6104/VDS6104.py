import time

import numpy as np
from enum import Enum
import socket

import pyvisa
import logging
import time
from devices.BaseScope.BaseScope import Scope
#from devices.OWON.vds6104.
#from devices.siglent.sds.SDS2000.Channel import SDS2kChannel
#from devices.siglent.sds.util import INR_HASHMAP
#import devices.siglent.sds.util as util
#from devices.siglent.sds.util import SiglentIDN 
#from devices.siglent.sds.SDS2000.Vertical import SDS2kVertical
#from devices.siglent.sds.SDS2000.Horizontal import SDS2kHorizontal
#from devices.siglent.sds.SDS2000.Trigger import SDS2kTrigger
from devices.BaseConfig import BaseScopeConfig, BaseDeviceConfig
#from devices.siglent.sds.SDS2000.Display import SDSDisplay
#from devices.siglent.sds.SDS2000.Acquisition import SDS2kAcquisition 
from devices.OWON.vds6104.vdsCommands import OWON_SCPI
from devices.OWON.vds6104.vdsParams import OWON_PARAM
from devices.OWON.vds6104.Horizontal import OWONHorizontal
from devices.OWON.vds6104.Vertical import OWONVertical
from devices.OWON.vds6104.Trigger import OWONTrigger


logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

class OWONScope(Scope):

    @classmethod
    def getScopeClass(cls, rm, urls, nrOfChan=None, host=None, scopeConfig: BaseScopeConfig = None):
        """This method will:
        1. Traverses all url's provided by parameter urls
        2.  returns either the class of a Tektronix TDS 2kC series oscilloscope and the corresponding VISA object, if the url or idn response matches, or 
        3. returns None for both, if not.
        
        This method will be called by the BaseScope class during a factory process of creating a new BaseScope object:
        a. An user calls BaseScope.getDevice()
        b. BaseScope.getDevice loops the list of registered subclasses
        c. Every subclass's getScopeClass will be called, searching for a match.
        d1. If so, BaseScope. getDevice calls the __init__ method of the matched subclass type to start its creation and
        exits by returning the correct scope object
        Or, by not finding a match at all:
        d2. exits by returning None.
        
        BaseScope needs the correct scope type and an opened VISA reference to the TDS scope device to excute above
        mentioned factory process. 

        getScopeClass returns a tuple (cls ,instr) where cls is the class of the object and instr the opened reference to the 
        device when matched, or (None, None) if not. 
        """    
        if cls is OWONScope:

            """
            Code below was stolen van Tekscope. This code has to be reorganized.
            
            """
            urlPattern = "USB" 
            mydev : pyvisa.resources.MessageBasedResource = None 


            for url in urls:
                if urlPattern in url:
                    mydev = rm.open_resource(url)
                    mydev.timeout = 10000
                    #mydev.chunk_size = 20480
                    
                    #mydev.encoding = 'latin_1'
                    #mydev.read_termination = None # See discussion https://github.com/pyvisa/pyvisa/issues/741
                    #mydev.write_termination = None 
                    #mydev.write('*cls') # clear ESR
                    #mydev.write("HEADER OFF\n") # No header => less data. TDS used during test was configured with no header. To be sure: turn it off.
                    desc = mydev.query("*IDN?") # this query should return string like OWON <model no.> <serial number> VX.XX.XX
                    #Remark: it also possible to tuse the mydev object properties. For now keep code as is.
                    
                    if desc.find("OWON") > -1: #OWON device found via IDN.
                        return (cls, mydev, scopeConfig)
            
                        
            if scopeConfig == None:
                return (None, None, None)
            for myConfig in scopeConfig:
                mydev = cls.SocketConnect(rm=rm, scopeConfig=myConfig)
                if mydev != None:
                    desc = mydev.query("*IDN?")
                    if desc.find("OWON") > -1: #OWON device found via IDN.
                        return (cls, mydev, myConfig)
            return (None, None, None)        

    @classmethod
    def SocketConnect(cls, rm:pyvisa.ResourceManager = None, scopeConfig: BaseScopeConfig = None,
                timeOut = 10000, readTerm = '\n', writeTerm = '\n')->pyvisa.resources.MessageBasedResource:
        myConfig: BaseScopeConfig = scopeConfig
        mydev = super().SocketConnect(rm,myConfig)
        if mydev != None:
            mydev.chunk_size = 20480000 # set to bigsize to prevent time if nrofsamples is large.
        return mydev

    def __init__(self, visaResc: pyvisa.resources.MessageBasedResource = None, myconfig: BaseScopeConfig = None ):
        """ 
            init: initialise a newly  created SiglentScope object. Because the pyvisa resource handle will be saved
            during the initing of BaseScope, this method calls super().__init__() 
        """
        super().__init__(visaResc, myconfig)
        super().setSCPICommand(OWON_SCPI, OWON_PARAM)
        self.horizontal = OWONHorizontal(visaResc)
        self.horizontal.setSCPICommand(OWON_SCPI, OWON_PARAM)
        self.vertical = OWONVertical(2, visaResc)
        self.vertical.setSCPICommand(OWON_SCPI, OWON_PARAM)
        self.trigger = OWONTrigger(self.vertical,visaResc)
        self.trigger.setSCPICommand(OWON_SCPI, OWON_PARAM)
        #self.display = SDSDisplay(visaResc)
        #self.acquisition = SDS2kAcquisition(visaResc)
        
        
    def query(self, cmd: str):
        return self.visaInstr.query(cmd)
    
    def write(self, cmd: str):
        self.visaInstr.write(cmd)


    @property
    def idn(self):
        """
            The idn command query identifies the instrument. According to the VDS6000 programming manual
            the format to be expected is to be: OWON <model no.> <serial number> VX.XX.XX

            Example: OWON VDS6102 1928036 V2.01.30
        """
        return self.query("*IDN?")
    
    def inr(self):
        """
            The INR? query reads and clears the contents of the INternal state change Register (INR). 
            The INR register (see table programming manual) records the completion of various internal operations 
            and state transitions.
        """
        inrResp = self.query("*INR?")
        return inrResp        
    
    def rst(self):
        """
            The RST command initiates a device reset. The RST sets recalls the default setup.
        """
        self.write("*RST")
    
    def sav(self, panelNr):
        """
            The SAV command stores the current state of the instrument in internal memory. The SAV command stores 
            the complete front-panel setup of the instrument at the time the command is issued."""
        self.write(f"*SAV{panelNr}")

    def rcl(self, panelNr):
        """
            The RCL command sets the state of the instrument, using one of the ten non-volatile panel setups, by 
            recalling the complete front-panel setup of the instrument. Panel setup 0 corresponds to the default panel 
            setup.
        """
        #TODO: checken of dit nog goed is.
        self.write(f"*RCL{panelNr}")

    def lock(self, enable):
        """
            The LOCK command enables or disables the panel keyboard of the instrument.
        """
        #TODO: checken of dit nog goed is.
        if (enable):
            self.write(f"LOCK ON")
        else:
            self.write(f"LOCK OFF")
    
    def isLocked(self):
        #TODO: checken of dit nog goed is.
        retstr = self.query(f"LOCK?")
        if (retstr=="LOCK ON"):
            return True
        else:
            return False
        
    def menu(self, enable:bool):
        myState = "ON"
        if (enable):
            myState = "ON"
        else:
            myState = "OFF"
        self.write(SCPI["SYSTEM"]["menu"](myState))
    
    def define(self, funct, param):
        #TODO: checken of dit nog goed is.
        match funct:
            case util.MATH_FUNC_ADD:
                self.write(f"DEFine EQN,'C1+C2'")
            case util.MATH_FUNC_SUB:
                self.write(f"DEFine EQN,'C1-C2'")
            case util.MATH_FUNC_MUL:
                self.write(f"DEFine EQN,'C1*C2'")
            case util.MATH_FUNC_DIF:
                self.write(f"DEFine EQN,'C1/C2'")
            case util.MATH_FUNC_FFT:
                self.write(f"DEFine EQN,'FFT({param})'")
            case util.MATH_FUNC_INT:
                self.write(f"DEFine EQN,'INTG({param})'")
            case util.MATH_FUNC_DIF:
                self.write(f"DEFine EQN,'DIFF({param})'")
            case util.MATH_FUNC_SQR:
                self.write(f"DEFine EQN,'SQRT({param})'")


    
    @property
    def memory_depth(self) -> int:
        """The query returns the maximum memory depth.

        :return: int
                    Returns the maximum memory depth
        """
        #TODO: checken of dit nog goed is.
        return (self.query(":ACQuire:MDEPth?"))

    @memory_depth.setter
    def memory_depth(self, mdepth: int):
        mdepth = min(self.memory_depth_values, key=lambda x: abs(x - mdepth))
        self.write(":ACQuire:MDEPth {}".format(mdepth))

    def autosetup(self):
        """ This command attempts to automatically adjust the trigger, vertical, and
        horizontal controls of the oscilloscope to deliver a usable display of the
        input signal. Autoset is not recommended for use on low frequency events
        (< 100 Hz).

        :return: Nothing
        """
        self.write(SCPI["SYSTEM"]["autoset"]())

   
    def save_setup(self, file_location: str):
        """This command saves the current settings to internal or external memory
        locations.

        Users can recall from local,net storage or U-disk according to requirements

        :param file_location: string of path with an extension “.xml”.
        """
        if file_location.endswith(".xml"):
            self.write(':SAVE:SETup EXTernal,”{}”'.format(file_location))
        else:
            raise ValueError("Add in string that contains .xml")

    def recall_setup(self, file_location: str):
        """This command will recall the saved settings file from external sources.

        Users can recall from local,net storage or U-disk according to requirements

        :param file_location: string of path with an extension “.xml”.
        """
        #TODO: checken of dit nog goed is.
        if file_location.endswith(".xml"):
            self.write(':RECall:SETup EXTernal,”{}”'.format(file_location))
        else:
            raise ValueError("Add in string that contains .xml")

    
    def arm(self):
        pass
    def default_setup(self):
        pass



            