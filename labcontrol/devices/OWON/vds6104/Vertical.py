import pyvisa as visa
import numpy as np
from devices.BaseScope.BaseVertical import Vertical
from devices.OWON.vds6104.Channel import OWONChannel

class OWONVertical(Vertical):
    """"Subclass of BaseVertical for OWON VDS6104 scope series. This class implements the baseclass."""

    @classmethod
    def getVerticalClass(cls, dev):
        """ Tries to get (instantiate) the device, based on the url"""
        if cls is OWONVertical:
            return (cls, 2)
        else:
            return None   

    def __init__(self, nrOfChan, dev, nHDivs = 10, nVDivs = 10 , visHDivs = 10, visVDivs = 8):
        super().__init__(nrOfChan, dev) # visa dev will be initted by the Baseclass
        self.perMeasDict = {}
        self.nrOfChan = nrOfChan
        self.channels =list()
        self.nrOfHoriDivs = nHDivs # maximum number of divs horizontally
        self.nrOfVertDivs = nVDivs # maximum number of divs vertically 
        self.visibleHoriDivs = visHDivs # number of visible divs on screen
        self.visibleVertDivs = visVDivs # number of visible divs on screen
        
        for i in range(1, nrOfChan+1):
            self.channels.append({i:OWONChannel(i, dev)})
            
    def chan(self, chanNr): 
        """Gets a channel, based on its index: 1, 2 etc.
        """
        return super().chan(chanNr)
    
    def setProcMode(self, mode):
        super().setProcMode(mode)
        
    def getMathSettings(self):
        """
        queries the current math setting of a TDS.
        MATH? will response will look like:
        MATH:DEFINE "FFT(CH1,HANNING)";
        VERTICAL:POSITION 0.0E0;SCALE 1.0E0;
        :MATH:FFT:HORIZONTAL:POSITION 5.0E1;SCALE1.0E0;
        :MATH:FFT:VERTICAL:POSITION 0.0E0;SCALE 1.0E0"""
        return self.visaInstr.query("MATH?")
    
    def getVerticalSettings(self):
        queryResStr = ""
        channr = 1
        for channel in self.channels:
            if channr != 1:
                queryResStr += ";:"
            chan:OWONChannel = channel[channr]
            chanQueryStr = self.visaInstr.query(f"{chan.name}?")
            queryResStr+=chanQueryStr
            channr=channr + 1
        return self.visaInstr.query(queryResStr)
            

