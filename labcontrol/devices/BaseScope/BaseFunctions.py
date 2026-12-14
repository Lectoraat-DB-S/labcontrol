import logging
import math
import lmfit
import numpy as np
import sys
import os

import matplotlib.pyplot as plt
from scipy.fft import fft
import multiprocessing
from multiprocessing import Process, Queue
import traceback


from devices.BaseScope.BaseChannel import Channel, WaveForm



from concurrent.futures import ProcessPoolExecutor

logger = logging.getLogger(__name__)
########## BASEFUNCTION ###########
class ScopeFunction(object):
    ADD = {0: "+"}
    SUB = {1: "-"}
    MUL = {2: "*"}
    FFT:dict = {3: "FFT"}
    PHASEFIT = {4: "PHASE"}
    VALIDFUNCTONS:list = [ADD, SUB, MUL, FFT, PHASEFIT]
    
    def __init__(self, theFunction:dict = None):
        self.functionType = None
        if type(theFunction) != dict or len(theFunction) != 1:
            return
        
        index = [i for i in range(0, len(ScopeFunction.VALIDFUNCTONS)) if (list(theFunction.values()))[0] in ScopeFunction.VALIDFUNCTONS[i].values()]
        if len(index)>0:
            self.functionType = theFunction

    def setOperands(self, oper1 =  None, oper2 = None):
        if oper1 == None and oper2 == None:
            logger.log("Trying to set operands of functions with NoneType!")
            
class ZeroCrossDetect(ScopeFunction):
    def __init__(self, theFunction = None):
        super().__init__(theFunction)   

    def find(self, inputSamp: np.array):
        """"""     
        # to find zero crossings, one need the offset    
        offset = np.mean(inputSamp)
        positive = inputSamp > offset
        idx = np.where(np.bitwise_xor(positive[1:], positive[:-1]))[0]
        return idx


class FFT(ScopeFunction):
    def __init__(self, chan: Channel = None):
        """Inits the BaseFFT.
        param: chan: the (visible) channel of whichthe FFT must be calculated"""
        super().__init__(ScopeFunction.FFT)
        self.scopeChan: Channel = chan
        self._FFT  = None
        self._freqAxis = None

    @property
    def freqAxis(self):
        if self.scopeChan == None or self.scopeChan.WF == None:
            logger.log(logging.ERROR, "Trying to create FFT frequency array of NoneType, return now... ")
            return
        if self.scopeChan.WF.xincr == None:
            self.scopeChan.capture()
       
        myfx = np.arange(self.scopeChan.WF.nrOfSamples)
        self._freqAxis = myfx*(1.0/(self.scopeChan.WF.xincr*self.scopeChan.WF.nrOfSamples))
        return self._freqAxis

    @property
    def FFT(self):
        if self.scopeChan == None or self.scopeChan.WF == None:
            logger.log(logging.INFO, "Trying to take the FFT of NoneType, return now... ")
            return
        if self.scopeChan.WF.xincr == None:
            self.scopeChan.capture()
        self._FFT = fft(self.scopeChan.WF.scaledYdata)
        return self._FFT
    
    def setOperands(self, oper1:Channel =  None, oper2:Channel = None):
        super().setOperands(oper1,oper2)
        if isinstance(oper1, Channel):
            self.scopeChan = oper1

    def setChan(self, newChan: Channel):
        self.scopeChan = newChan

    def get(self):
        myftt= self.FFT
        return (self.freqAxis,self.FFT)
    
    def plot(self, captureFirst: bool = False, linear: bool = True, aliasing:bool = False, autoRange: bool = True):
        """Convenient function for showing a Matplotlib of this fft.
        This function is under construction, it doesn't take the number of samples used for FFT calclulation into
        account. See: https://dsp.stackexchange.com/questions/78188/units-of-a-fast-fourier-transform-fft-and-spectrogram
        Parameters:
            captureFirst: make capture first (True) or not. Default = False.
            linear      : True for lineair axis, False to dB plot. Default = True
            aliasing    : Plotting a complete FFT bin (True), of half of it (False), to prevent aliasing. Default = False
            autoRange   : Automatic scaling of FFT, based on a power threshold.
        """

        #TODO: implement autoRange
        if self.scopeChan == None or self.scopeChan.WF == None:
            logger.log(logging.ERROR, "Trying to plot FFT without source channel set or data")
            return
        if captureFirst:
            self.scopeChan.capture()
        myfig = plt.figure()
        if not aliasing:
            currFreqAxisSize = int(len(self.freqAxis)/2)
            plotFreqAxis = self.freqAxis[0:currFreqAxisSize-1]
            plotFFTAxis = self.FFT[0:currFreqAxisSize-1]
        else:
            plotFreqAxis = self.freqAxis
            plotFFTAxis = self.FFT
        if autoRange:
            maxFFT = np.max(abs(plotFFTAxis))
            threshold = maxFFT*0.707
            autoRangeFFTBoolIndex = abs(plotFFTAxis)>threshold
            myindex = np.where(autoRangeFFTBoolIndex == True)
            myMaxindex = int(myindex[0])*2
            plotFFTAxis = plotFFTAxis[0:myMaxindex-1]
            plotFreqAxis = plotFreqAxis[0:myMaxindex-1]
        if linear:
            plt.plot(plotFreqAxis, np.abs(plotFFTAxis))
        else:
            plt.plot(np.log10(plotFreqAxis), 20*np.log10(np.abs(plotFFTAxis)))
        plt.title(f"FFT of Channel {self.scopeChan.name}")
        axs = myfig.get_axes()
        axs[0].set_xlabel("frequency [Hz]")
        axs[0].set_ylabel("|X(f)|")
        axs[0].grid(True)
        #plt.show()

        return myfig
    

class SineFitter(object):

    VALID_METHODS = ['least_squares', 'differential_evolution', 'brute',
                    'basinhopping', 'ampgo', 'nelder', 'lbfgsb', 'powell', 'cg',
                    'newton', 'cobyla', 'bfgs', 'tnc', 'trust-ncg', 'trust-exact',
                    'trust-krylov', 'trust-constr', 'dogleg', 'slsqp', 'emcee',
                    'shgo', 'dual_annealing']


    """A class for fitting a model of a sine,"""
    def __init__(self, amp=1, freq=1000, phase=0, offset=0, debug=False):
        self._amp = amp
        self._freq = freq
        self._phase = phase
        self._offset = offset
        self._model = lmfit.Model(self.sine_function)
        self._params = None
        self._method = "basinhopping"
        self._result = None
        self._fitSummary = None
        self._WF: WaveForm = None
        self._bestValues = None
        self._xdat = None
        self._ydat = None
        self._yfit = None
        #best estimation section
        self._bestAmp = 0
        self._bestFreq = 0
        self._bestPhase = 0
        self._bestOffset = 0
        self._debugPrint = debug
         
    @property
    def model(self):
        return self._model
    
    @property
    def fitSummary(self):
        return self._fitSummary
    
    @fitSummary.setter
    def fitSummary(self, newSummary):
        if newSummary == None:
            return
        else:
            self._fitSummary = newSummary
            self._bestValues = newSummary['best_values']

    @property
    def bestValues(self):
        return self._bestValues
    
    @bestValues.setter
    def bestValues(self, newBestVals):
        if newBestVals == None:
            return
        else:
            self._bestValues = newBestVals
    
    # Best properties
    @property
    def bestAmp(self):
        if self.bestValues == None:
            return None
        
        return self.bestValues["amp"]
    
    @property
    def bestFreq(self):
        if self.bestValues == None:
            return None
        return self.bestValues["freq"]
    
    @property
    def bestPhase(self):
        if self.bestValues == None:
            return None
        return self.bestValues["phase"]
    
    @property
    def bestOffset(self):
        if self.bestValues == None:
            return None
        return self.bestValues["offset"]
    
    

    def sine_function(self, x, amp, freq, phase, offset):
        return amp * np.sin((2*np.pi*freq * x) + phase) + offset

    @property
    def WF(self):
        return self._WF
    
    @WF.setter
    def WF(self, newWF):
        self._WF = newWF

    @property
    def amp(self):
        return self._amp

    @amp.setter
    def amp(self, newVal):
        """Property for setting the amp parameter of the SineModel. This method also call the makeParam function of this class,
        in order to set the proper lmfit params for doing the fit."""
        self._amp = newVal
        #self.makeParam()
    
    @property
    def phase(self):
        return self._phase

    @phase.setter
    def phase(self, newVal):
        self._phase = newVal
        #self.makeParam()


    @property
    def offset(self):
        return self._offset 

    @offset.setter
    def offset(self, newVal):
        self._offset = newVal
        #self.makeParam()   

    @property
    def freq(self):
        return self._freq

    @freq.setter
    def freq(self, newVal):
        self._freq = newVal
        #self.makeParam()

    @property
    def phaseDeg(self):
        return (self.phase*180.0)/math.pi
    
    @property
    def params(self):
        return self._params

    @params.setter
    def params(self, fitParams):
        self._params = fitParams

    @property 
    def method(self):
        return self._method
    
    @method.setter
    def method(self, newMethod):
        if newMethod in SineFitter.VALID_METHODS:
            self._method = newMethod

    @property     
    def xdat(self):
        self._xdat = self._WF.scaledXdata
        return self._xdat

    @property     
    def ydat(self):
        self._ydat = self._WF.scaledYdata
        return self._ydat    

    @property     
    def yfit(self):
        return self._yfit
    

    @yfit.setter     
    def yfit(self, newFitData):
        self._yfit = newFitData
            

    def setData(self, xdata, ydata):
        self._xdat = xdata
        self._ydat = ydata

    def setAPrioriData(self, amp=0, freq=0, phase=0, offset = 0):
        self.amp = amp
        self.freq = freq
        self.phase = phase
        self.offset = offset
    

    def makeParam(self):
        #TODO: check whether 0.95*self will work. Goal: better control over variantion of parameters.
        self.params = self.model.make_params(amp={'value': self.amp, 'min': 0.95*self.amp, 'max': 1.05*self.amp, 'vary': True},
                            freq={'value': self._freq, 'min': 0.01*self._freq, 'max': 1.1*self._freq, 'vary': True},
                            phase={'value': self._phase, 'min': -np.pi, 'max': np.pi, 'vary': True},
                            offset={'value': self._offset, 'min': -0.1, 'max': +0.1, 'vary': True})
        #self.params.create_uvars()
    


    def makeFit(self):
        self.makeParam()
        self._result = self.model.fit(data=self.ydat, params=self.params, x=self.xdat, 
                                       method=self.method)
        self.fitSummary = self._result.summary()
        self.yfit = self.sine_function(self.xdat, self.bestAmp, self.bestFreq, self.bestPhase, 
                                       self.bestOffset)
        
    def makefit_mp_worker(self, outQueue):
        if self._debugPrint:
            print(f"fit worker with pid:{multiprocessing.current_process().pid} starts running")
        outDict = {}
        self.makeParam()
        self._result = self.model.fit(data=self.ydat, params=self.params, x=self.xdat, 
                                       method=self.method)
        self.fitSummary = self._result.summary()
        outDict.update(self.bestValues)
        outQueue.put(outDict)
        if self._debugPrint:
            print(f"worker with pid:{multiprocessing.current_process().pid} exits now")

    def printFittedParam(self):
        print(f"Value of fitted amp: {self.amp}")
        print(f"Value of fitted freq: {self.freq}")
        print(f"Value of fitted phase: {self.phase}")
        print(f"Value of fitted offset: {self.offset}")

    #TODO: statistische gegevens eruit halen: hoe goed is de fit?
    #TODO: beter om het lmfit ingebouwde lmfit sinus model te pakken?
    #TODO: een plot functie om te zin of de fit gelukt is. En op basis daarvan een functie om melding te krijgen als 
    # fit onder en bepaalde grens komt.



class PhaseEstimator(ScopeFunction):
    
    procs: list = None
    myInstance = None
    
    def __init__(self, inputWF:WaveForm=None, outputWF:WaveForm=None, fitVersion = 2, debugPrint=True):
        super().__init__(ScopeFunction.PHASEFIT)
        self._debug = debugPrint
        #TODO: create input- and outputfitter setters and getters for changing the fitting waveform function.
        #direct onderstaande is eerste versie curvefit software: met/zonder elementaire multiprocessing, waarbij process 1x gebruikt wordt.
        if PhaseEstimator.procs != None: # This means init has been called before. Could mean processes are still running or waiting
            if len(PhaseEstimator.procs) != 0: 
                # Yep. There are processes still alive. Either you will use those ones, or kill them first and create new ones.
                #TODO: use logging instead.
                print("PhaseEstimator: trying to create fitting processes while List of processors is not None. Please quit current EStimator first.")
            return
        self._fitVersion = fitVersion
        self._inputWF:WaveForm = None
        self._inputData = None
    

        self._outputWF:WaveForm = None
        self._output = None
        self._debug = debugPrint
        self._phaseDiff = None

        if fitVersion == 1:  
            self._inputFitter = SineFitter(debug=debugPrint)
            self._outputFitter = SineFitter(debug=debugPrint)
        else:
            #Dit is de tweede versie: herbruikbare fitprocessen die via een proxy bestuurd worden.
            self._inputFitter:FittingProcessProxy = None
            self._outputFitter:FittingProcessProxy = None
            #method below creates input and output queues needed and assignment to proxies.
            self.create_mp_fit_workers()
        
        
        if inputWF != None:
            self._inputWF = inputWF
            self._inputData = inputWF.scaledYdata
            

        if outputWF != None:
            self._outputWF = outputWF
            self._output = outputWF.scaledYdata

    def setOperands(self, oper1:WaveForm=None, oper2:WaveForm=None):
        super().setOperands(oper1, oper2)

        if isinstance(oper1,WaveForm) and isinstance(oper2,WaveForm): 
            self.setWFs(oper1, oper2)
        else:
            logger.log(logging.CRITICAL, "Try to set estimater without setting correct operandtypes!")
            return


    @property
    def inputFitter(self):
        return self._inputFitter
    
    #@inputFitter.setter
    #def inputFitter(self, newFitterObj):
    #    if newFitterObj != None:
    #        self._inputFitter = newFitterObj

    @property
    def outputFitter(self):
        return self._outputFitter

    #@inputFitter.setter
    #def outputFitter(self, newFitterObj):
    #    if newFitterObj != None:
    #        self._outputFitter = newFitterObj


    @property
    def inputWF(self):
        return self._inputWF
    
    @inputWF.setter
    def inputWF(self, inWF: WaveForm):
        if inWF.any() != None:
            self._inputWF = inWF
            self._inputData = self._inputWF.scaledYdata
            self._inputFitter.WF = inWF
            

    @property
    def input(self):
        return self._inputData
    
    @input.setter
    def input(self, signal):
        if signal.any() != None:
            self._inputData = signal

    @property
    def outputWF(self):
        return self._outputWF
    
    @outputWF.setter
    def outputWF(self, outWF: WaveForm):
        if outWF.any() != None:
            self._outputWF = outWF
            self._output = self._outputWF.scaledYdata
            self._outputFitter.WF = outWF
    
    @property
    def output(self):
        return self._output
    
    @output.setter
    def output(self, signal):
        if signal.any() != None:
            self._output = signal 

    @property
    def phaseDiffRAD(self):
        """
        Returns the phase difference between output en input in rad.
        """
        #return (self._phaseDiff*180.0)/math.pi
        self._phaseDiff = self._outputFitter.bestPhase - self._inputFitter.bestPhase

        return self._phaseDiff
    
    @property
    def phaseDiffDEG(self):
        self._phaseDiff = self._outputFitter.bestPhase - self._inputFitter.bestPhase

        return (self._phaseDiff*180.0)/math.pi

    def setWFs(self, inWF: WaveForm = None, outWF: WaveForm = None):
        if inWF == None or outWF == None:
            logger.log(logging.WARNING, "Trying to set (one of) estimator WF with a None type")
            return
        self._inputWF = inWF
        self._outputWF = outWF

    def setAPriori(self, ampIn=0, ampOut=0, freq=0, phase=0, offset=0):
        """
        set input param for lmfit with some known values
        """
        #set input param for lmfit with some known values
        if self._debug:
            print("PhaseEstrimator: setting a priori data for fitters.")
        self._inputFitter.WF = self._inputWF
        self._outputFitter.WF = self._outputWF
        self._inputFitter.setAPrioriData(ampIn,freq,phase,offset)
        self._outputFitter.setAPrioriData(ampOut,freq,phase,offset)

    def mp_fit_once(self):
        # Each process will get 'chunksize' nums and a queue to put his out
        # dict into
        
        PhaseEstimator.procs= list() # ugly code, should do some checking here.
        resultQueue1 = multiprocessing.Queue()
        resultQueue2 = multiprocessing.Queue()
        #chunksize = int(math.ceil(len(bufSize) / float(nprocs)))

        
        p1 = multiprocessing.Process(
                target=self._inputFitter.makefit_mp_worker,
                args=(resultQueue1, ))
        PhaseEstimator.procs.append(p1)
        p1.start()
        if self._debug:
            print(f"process with pid={p1.pid} started.")
        p2 = multiprocessing.Process(
                target=self._outputFitter.makefit_mp_worker,
                args=(resultQueue2, ))
        PhaseEstimator.procs.append(p2)
        p2.start()
        if self._debug:
            print(f"process with pid={p2.pid} started.")

        #Now wait on the two process queues:
        self.inputFitter.bestValues = resultQueue1.get()    
        self.outputFitter.bestValues = resultQueue2.get()
        #And for safety: wait on both processes to finish
        for p in PhaseEstimator.procs:
            myp:multiprocessing.Process = p
            print(f"waiting for process with p: {myp.pid} to join")
            p.join()
        PhaseEstimator.procs.clear()
        return
    
    def create_mp_fit_workers(self):
        if PhaseEstimator.procs != None: # This means init has been called before. Could mean processes are still running or waiting
            if len(PhaseEstimator.procs) != 0: # Yep. There are processes still alive. Either you will use those ones, or kill them first and create new ones.
                #TODO: use logging instead.
                print("PhaseEstimator: trying to create fitting processes while List of processors is not None. Please quit current EStimator first.")
            return
        else: # there's no list, so create one.
            PhaseEstimator.procs = list()
        
        dataQueue1 = multiprocessing.Queue()
        dataQueue2 = multiprocessing.Queue()
        
        resultQueue1 = multiprocessing.Queue()
        resultQueue2 = multiprocessing.Queue()
        

        p1 = FittingProcess(name="inputFitter",inQueue=dataQueue1, outQueue=resultQueue1)
        PhaseEstimator.procs.append(p1)
        p1.start()
        if self._debug:
            print(f"process with pid={p1.pid} started.")
            
        p2 = FittingProcess(name="outputFitter", inQueue=dataQueue2, outQueue=resultQueue2)
        PhaseEstimator.procs.append(p2)
        p2.start()
        if self._debug:
            print(f"process with pid={p2.pid} started.")
            
        if self._debug:
            print("Estimator: creating proxies")
        self._inputFitter = FittingProcessProxy(name="inputFitter",inQueue=dataQueue1, outQueue=resultQueue1)
        self._outputFitter = FittingProcessProxy(name="outputFitter",inQueue=dataQueue2, outQueue=resultQueue2)
        if self._debug:
            print("Estimator: multiprocessing fit workers have been created.")

    def create_mp_fit_pool(self):
        """
        Work in progress: below doesnt work yet. It might needs redesign of estimator: just one input queue and one output queue, instead of two. But this will need the dispatching of the batch to the proper calling source. Options:
        - putting an id or a name of the caller proxy
        - using some kind of async caller or a flexible callback functionality 
        """
        if PhaseEstimator.procs != None: # This means init has been called before. Could mean processes are still running or waiting
            if len(PhaseEstimator.procs) != 0: # Yep. There are processes still alive. Either you will use those ones, or kill them first and create new ones.
                #TODO: use logging instead.
                print("PhaseEstimator: trying to create fitting processes while List of processors is not None. Please quit current EStimator first.")
            return
        else: # there's no list, so create one.
            PhaseEstimator.procs = list()
        
        dataQueue1 = multiprocessing.Queue()
        dataQueue2 = multiprocessing.Queue()
        
        resultQueue1 = multiprocessing.Queue()
        resultQueue2 = multiprocessing.Queue()
        
        self._inputFitter = FittingProcessProxy(inQueue=dataQueue1, outQueue=resultQueue1)
        self._outputFitter = FittingProcessProxy(inQueue=dataQueue2, outQueue=resultQueue2)
        
        #with ProcessPoolExecutor() as executor:
        #executor.map(PhaseFittingProcessProxy, (inQueue=dataQueue1, outQueue=resultQueue1))
        
        with ProcessPoolExecutor() as executor:
            executor.submit(FittingProcess, inQueue=dataQueue1, outQueue=resultQueue1,)
            executor.submit(FittingProcess, inQueue=dataQueue2, outQueue=resultQueue2,)
        


    def startFitting(self):
        #deze functie stuurt apriori schatting params + samples scope via proxy naar proces.
        #Dus moet eerst apriori schatting gemaakt zijn
        if self._debug:
            print("PhaseEstimator starts fitting process.")
        self._inputFitter.startFitting()
        self._outputFitter.startFitting()
    
    def WaitForFitResult(self):
        """
        """
        if self._debug:
            print("PhaseEstimator waits for best values for fitters.")
        self._inputFitter.getBestValues()
        self._outputFitter.getBestValues()
            
    def getFitResults(self):
        pass
    
    def quit(self):
        if self._debug:
            print("send messages to stop processes")
        self._inputFitter.endProcess()
        self._outputFitter.endProcess()
        if self._debug:
            print("wait for processes to join")
        for p in PhaseEstimator.procs:
            myp:multiprocessing.Process = p
            print(f"waiting for process with p: {myp.pid} to join")
            p.join()
    
        print("All processes joined, Bye, bye.....")
        PhaseEstimator.procs.clear()
        
        
        
    def estimate(self):
        """
        Estimates the phase difference between input and output, assuming fitparams for both signals have been set.
        """
        
        #self._inputFitter.makeFit()
        #self._inputFitter.mp_makefit(832, 4)
        #self._outputFitter.makeFit()
        #self._outputFitter.mp_makefit(832,4)
        if self._fitVersion == 1:
            if self._debug:
                print("Running mp fit once")
            self.mp_fit_once()
        else:
            #For in- and output: 1. create lmfit params 2. create messages + put in queues 
            # 3. Processes start fitting after getting the data from the queues.
            self.startFitting()     
            # Wait for result: owner thread/process of this code will wait until it is 
            # able to get the fitresult from both resultqueues. 
            self.WaitForFitResult()        
        
        
        #TODO: check chi squared value or other indication of fit.
            
        #if self._debug:
            # y = A sin (2 pi f t + phi),  waar is een zerocrossing?
            # als sin (x)=0 dus als x =0 mod pi. dus als 2 pi f t = -phi
            # dus als t = -phi/(2 pi f)
            #self.bestAmp, self.bestFreq, self.bestPhase, 
        #    self.plot()                        
        #    self.printResults()
         
        return  self._outputFitter.bestPhase - self._inputFitter.bestPhase
    
    def printResults(self):
        print(f"Resultaten fitting")
        print(f"Input: amplitude = {self.inputFitter.bestAmp}\n frequentie = {self.inputFitter.bestFreq}.\n fase = {self.inputFitter.bestPhase}\n" + 
              f"offset = {self.inputFitter.bestOffset}")
        print(f"Output: amplitude = {self.outputFitter.bestAmp}\n frequentie = {self.outputFitter.bestFreq}.\n fase = {self.outputFitter.bestPhase}\n" + 
              f"offset = {self.outputFitter.bestOffset}")
    
    def plotResults(self, title=None):
        if title == None:
            mytitle = "Phase Estimation Result"
        else:
            mytitle = title
        fig, axs = plt.subplots(2)
        fig.suptitle(mytitle)
        axs[0].plot(self._inputFitter.xdat, self._inputFitter.ydat, self._inputFitter.xdat, self._outputFitter.ydat)
        axs[1].plot(self._inputFitter.xdat, self._inputFitter.ydat, self._inputFitter.xdat, self._outputFitter.ydat,
                    self._inputFitter.xdat, self._inputFitter.yfit, self._inputFitter.xdat, self._outputFitter.yfit)
        axs[0].set_title("input data")
        axs[1].set_title("fitted sinefunctions on data")
        #TODO: create new subplot with only fitted function and a grahpical indication of the phaseDiff found.
        return fig, axs

    def plot(self):
        plt.ion()
        #tzc_in = -1* self.inputFitter.bestPhase/(2*math.pi*self.inputFitter.bestFreq)
        #tzc_out = -1* self.outputFitter.bestPhase/(2*math.pi*self.outputFitter.bestFreq)
        x = -1* math.asin (self.inputFitter.bestOffset/self.inputFitter.bestAmp) 
        print(f"x waarde = {x}")
        tzc_in = (x- self.inputFitter.bestPhase)/(2*math.pi*self.inputFitter.bestFreq)
        x = -1* math.asin (self.outputFitter.bestOffset/self.outputFitter.bestAmp) 
        tzc_out = (x- self.outputFitter.bestPhase)/(2*math.pi*self.outputFitter.bestFreq)
        print(f"x waarde = {x}")
        print(f"zero crossing in:{tzc_in}")
        print(f"zero crossing out:{tzc_out}")
        #nfit = self.inputFitter.yfit
        infit = self.inputFitter.yfit
        index = np.where(infit >= 0)
        
        myindex = index[0][0]-1
        fig = plt.figure()
        ax = plt.gca()
        # first plot original input data
        ax.plot(self._inputFitter.xdat, self._inputFitter.ydat, self._inputFitter.xdat, self._outputFitter.ydat,
                    self._inputFitter.xdat, self._inputFitter.yfit, self._inputFitter.xdat, self._outputFitter.yfit)
        
        #markers voor zero crossing
        ax.plot([ tzc_in], 0,'o') #marker for zero cross of input signal
        ax.plot([ tzc_out], [0],'o')
        #ax.plot([0, tzc_out],'o') #marker for zero cross of output signal
        line1y =[0, self.inputFitter.bestAmp*1.2]   
        line1x =[tzc_in, tzc_in]
        line2y =[0, self.inputFitter.bestAmp*1.2]
        line2x =[tzc_out, tzc_out]
        if tzc_out > tzc_in:
            line3x =[tzc_in*0.8, tzc_out*1.2]
        else:
            line3x =[tzc_out*0.8, tzc_in*1.2]
        line3y = [self.inputFitter.bestAmp*1.1, self.inputFitter.bestAmp*1.1]
        ax.plot(line1x,line1y,linestyle=':', color='k') # vertical line from first  zc  
        ax.plot(line2x,line2y,linestyle=':', color='k') # vertical line from second  zc
        ax.plot(line3x,line3y,linestyle=':', color='k') # horizontal line, connecting line1 and line 2
        ax.text(line3x[1], line3y[1] , f'Phase_diff {self.phaseDiffDEG} degrees (estimate)', style='italic',
        bbox={'facecolor': 'red', 'alpha': 0.5, 'pad': 10})
        
        plt.title(f"Sampled & parameterized in- & output waveforms", fontsize=14, fontweight='bold')
        ax.set_xlim(min(self.inputFitter.xdat), max(self.inputFitter.xdat))
        #ax.set_ylim(-1, 1)
        fig.suptitle('With estimated phase', fontsize=11)
        #ax.title.set_text(f"Sampled & parameterized waveforms")
        ax.legend(["sampled input", "sa mple output","fitted input","fitted output"], loc="lower right")
        input(f'Press [Enter] to proceed to the next plot.')
        plt.clf()


########## BASEMATH ###########
class ScopeMath(object):
    """A class for holding software defined scopefunctions"""
    def __init__(self):
        self.functions:list = [] # list for holding the function
        self.functions.append(FFT())
        #self.functions.append(PhaseEstimator()) #16-5-2026: TODO: fix this. If add PhaseEstimator now, the PhaseEstimator will start the mp processes, which is unwanted side effect for now. The reason for all this is the fact that the API of scopemath is unclear. For PhaseEstimator is a seperate function.

    def add(self, aFunction: ScopeFunction):
        self.functions.append(aFunction)
    
    def remove(self, aFunction: ScopeFunction):
        """Removes a function from the BaseVertical list. Called by BaseVertical."""
        pass

    #def get(self, aFunction: BaseFunction):
    #    pass

    def get(self, functionStr: str = None, oper1 = None, oper2 = None):
        # self.functions is a list, which element is a dict. So from every item of the list functions, one wants to have the value of the
        # functionType member of the BaseFunction element in the list
        # So the line of code is: (self.function[i]).values(), because every dict element of list has only one value elemet
        if functionStr == None:
            return
        myFunction:ScopeFunction = None
        index = [i for i in range(0, len(self.functions)) if functionStr in self.functions[i].functionType.values()]
        if index != None and len(index)==1:
            myFunction =  self.functions[index[0]]

        if myFunction is None:
            return None
        if oper1 is None:
            return myFunction
        elif oper2 is None:
            myFunction.setOperands(oper1)
        else:
            myFunction.setOperands(oper1, oper2)
        return myFunction
            
            
            
    #def get(self):
    #    return self.functions

    def clear(self):
        "Clears all added functions"
        self.functions.clear()
    
    def visible(self, aFunction: ScopeFunction=None, status: bool=True):
        """Defines whether or not the function will be Visible"""
        pass

class FitProcessQueueData:
    def __init__(self, amp, freq, phase, offset, xdata, ydata):
        self.amp = amp
        self.freq = freq
        self.phase = phase
        self.offset = offset
        self.xdata = xdata
        self.ydata = ydata
        

class FittingProcess(Process):
    """
    A custom Process class for fitting a parameterized sine function on given data.
    
    A FittingProcess object provides a convenient way of utilizing Python's parallellism capabilities from the multiprocessing package. FittingProcess inherits processing stuff from multiprocessing.Process and combines it with lmfit functionalty for doing fitting of a parameters of an arbitrary function on given input data. The default fit function of FittingProcess is a sine function. and a customized  :func:`run` method, this class offers an easy to use, reusable process object for doing sinewave parameters fitting on sampled data.
    
    Creation:
    
    A FittingProcess object can only be created by using FittingProcess default constructor. The newly created object can be started by used multiprocessing default start() method, which starts the execution FittingProcess implemented :func:`run` method.
    
    Usage:
    A started FittingProcess object communicates through an input and an output queue. To perform a fit, one have to put a FitProcessQueueData object into the input queue of the running FittingProcess, which will start fitting by using lmfit. When fitting completes, FittingProcess puts a lmfit bestvalues dict into the output queue, after which FittingProcess is ready to accept a new fitjob. FittingProcess will break from its run method when it gets a "STOP" string out the input queue.
    
    Advise: use FittingProcessProxy for interfacing with a FittingProcess object.
    """
    
    def __init__(self, name:str = None, inQueue=None, outQueue=None, method = "basinhopping", debugPrint = True):
        """
        FittingProcess initializer.

        Creates a multiprocessing.Process object. 
        
        Creation:
        ---------
        >>> inputQ = multiprocessing.Queue()
        >>> outputQ = multiprocessing.Queue()
        >>> procs = []
        >>> p1 = FittingProcess(args=(inputQ, outputQueue))
        >>> procs.append(p1)
        >>> p1.start()

        Parameters
        ----------
        inQueue : a multiprocessing.Queue(), required
            the input queue object for sending new param and new datastart.
        outQueue : a multiprocessing.Queue(), required
            the output queue object to put the best values of fit in.
        method  : string, optional
            Method to be used by lmfit.fit(). Default value = "basinhopping".
        debugPrint : boolean, optional, default value = True 
            boolean flag for debug printing out. Defaults to True.
        """
        super(FittingProcess, self).__init__()
        self._name = name
        self._inQueue:Queue = inQueue
        self._outQueue:Queue = outQueue
        self.model = lmfit.Model(self.sine_function)
        self.method = method
        self.debug = debugPrint

    def debugPrint(self, msg):
        if self.debug:
            print(f"process with pid={self.pid} says: {msg}")

    @property
    def inQueue(self):
        return self._inQueue
    
    @inQueue.setter
    def inQueue(self, newInQueue):
        self._inQueue = newInQueue
        
    @property
    def outQueue(self):
        return self._outQueue
    
    @outQueue.setter
    def outQueue(self, newOutQueue):
        self._outQueue = newOutQueue
    
    def sine_function(self, x: float, amp: float, freq: float, phase: float, offset: float):
        """
        Sine function to be used for fitting on sinusoidal data acquired.
        
         Parameters
        -----------
        x : float, required
            Multiple time instances to calculate the function value for. Must be a np.array.
        amp : float, required
            the amplitude.
        freq : float, required 
            the frequency.
        phase : float, required 
            the phase shift.
        offset : float, required
            the (DC) offset.
        return : function value according to the formula: = amp * np.sin((2*np.pi*freq * x) + phase) + offset
        inQueue : a multiprocessing.Queue(), required
            the input queue object for sending new param and new datastart.
        outQueue : a multiprocessing.Queue(), required
            the output queue object to put the best values of fit in.
        method  : string, optional
            Method to be used by lmfit.fit(). Default value = "basinhopping".
        debugPrint : boolean, optional, default value = True 
            boolean flag for debug printing out. Defaults to True.    
        """
        return amp * np.sin((2*np.pi*freq * x) + phase) + offset
    
    def run(self):
        outDict: dict = {}
        logger.info(f"FittingProcess {self.name}, {self.pid} starts running")
        self.debugPrint("run method of PhaseFitting has been started")
        for func  in iter( self.inQueue.get, 'STOP'):
            #API: for doing a new fit, messages must be added to inQueue, both of them are dict():
            # 1. Firstly, the new params needed for lmfit, have to be send by inQueue  this process.
            # 2. Secondly, the new samples will be retrieved from inQueue, so fitting can start. 
            # Presume queue.get() to be blocking if nothing is in queue.
            try:
                outDict.clear()
                self.debugPrint("got some data from the queue")
                mydat:FitProcessQueueData = func[0]    # get the fitdata from inQueue
                #Give lmfit new params
                myNewParam = self.model.make_params(amp={'value': mydat.amp, 'min': 0.95*mydat.amp, 'max': 1.05*mydat.amp, 'vary': True},
                                freq={'value': mydat.freq, 'min': 0.9*mydat.freq, 'max': 1.1*mydat.freq, 'vary': True},
                                phase={'value': mydat.phase, 'min': -np.pi, 'max': np.pi, 'vary': True},
                                offset={'value': mydat.offset, 'min': -0.1, 'max': +0.1, 'vary': True})
                #get x,y samples out of the newSamplesDict
                newXDat = mydat.xdata
                newYDat = mydat.ydata
                self.debugPrint("Start fitting")
                myResult = self.model.fit(data=newYDat, params=myNewParam, x=newXDat, 
                                        method=self.method)
                #TODO: nu worden alleen de best values in de queue gezet. Mogelijk beter om hele resultaat object van lmfit.model.fit in de queue te zetten, ook al is (veel?) meer bytes dat over moet. Het voordeel is een interface dat meer (lmfit) standaard standaar is, waar enorm veel info uit te halen is. 
                mySummary = myResult.summary()
                myBestVals:dict = mySummary['best_values']
                print(f"Value of fitted amplitude {myBestVals['amp']}, fitter {self.name}, pid ={self.pid}")
                outDict.update(myBestVals)
                
                #finally put the bestvalues from the fit in outQueue.
                self.debugPrint("putting bestvals into queue")
                self.outQueue.put(outDict)
            except Exception as e:
                # Print the exception message
                self.debugPrint(f"An error occurred: {e}")
        
                # Print the full traceback for debugging
                print("Full traceback:")
                traceback.print_exc()
                logger.error(f"FittingProcess ({self.name}, pid = {self.pid}) run into ERROR ={e}. Sending ERROR now.")
                self.outQueue.put("ERROR")
                break    
            logger.info(f"FittingProcess ({self.name}, pid = {self.pid}) finished work. Ready for new input!")
            self.debugPrint("Finished work, ready for accepting new fitjob")
        self.debugPrint("Loop ended. I will be killed soon. Bye Bye!")

class FittingProcessProxy:
    
    """
    A complementary stub for PhaseFittingProcess class. At this moment it resembles class SineFitter as much as possible, for easy integration into PhaseEstimator.
    """
    
    def __init__(self, name:str = None, inQueue=None, outQueue=None, amp=1, freq=1000, phase=0, offset=0, debug=True ):
        self._name = name
        self._inQueue:Queue = inQueue    #This is the input queue of the process
        self._outQueue:Queue = outQueue  #This is the output queue of the process
        #all sine functions parameters
        self._amp = amp
        self._freq = freq
        self._phase = phase
        self._offset = offset
        #result member for storing lmfit result object (future use)
        self._result = None
        #Oscilloscsope related data
        self._WF: 'WaveForm' = None
        self._xdat = None
        self._ydat = None
        #lmfit estimation section
        self._yfit = None # the fitted sine 
        self._fitSummary = None
        self._bestValues = None
        self._bestAmp = 0
        self._bestFreq = 0
        self._bestPhase = 0
        self._bestOffset = 0
        #a flag selecting verbose output.
        self._debugPrint = debug
        
    def sine_function(self, x: float, amp: float, freq: float, phase: float, offset: float):
        """
        Sine function to be used for fitting on sinusoidal data acquired.
        
         Parameters
        -----------
        x : float, required
            Multiple time instances to calculate the function value for. Must be a np.array.
        amp : float, required
            the amplitude.
        freq : float, required 
            the frequency.
        phase : float, required 
            the phase shift.
        offset : float, required
            the (DC) offset.
        return : function value according to the formula: = amp * np.sin((2*np.pi*freq * x) + phase) + offset
        inQueue : a multiprocessing.Queue(), required
            the input queue object for sending new param and new datastart.
        outQueue : a multiprocessing.Queue(), required
            the output queue object to put the best values of fit in.
        method  : string, optional
            Method to be used by lmfit.fit(). Default value = "basinhopping".
        debugPrint : boolean, optional, default value = True 
            boolean flag for debug printing out. Defaults to True.    
        """
        return amp * np.sin((2*np.pi*freq * x) + phase) + offset
    
    @property
    def inQueue(self):
        return self._inQueue
    
    @inQueue.setter
    def inQueue(self, newInQueue):
        if self._debugPrint:
            print("Proxy is setting inQueue")
        self._inQueue = newInQueue
        
    @property
    def outQueue(self):
        return self._outQueue
    
    @outQueue.setter
    def outQueue(self, newOutQueue):
        if self._debugPrint:
            print("Proxy is setting outQueue")
        self._outQueue = newOutQueue
        
    @property
    def model(self):
        return self._model
    
    @property
    def fitSummary(self):
        return self._fitSummary
    
    @fitSummary.setter
    def fitSummary(self, newSummary):
        if newSummary == None:
            return
        else:
            self._fitSummary = newSummary
            self._bestValues = newSummary['best_values']

    @property
    def bestValues(self):
        return self._bestValues
    
    @bestValues.setter
    def bestValues(self, newBestVals):
        if newBestVals == None:
            return
        else:
            self._bestValues = newBestVals
    
    # Best properties
    @property
    def bestAmp(self):
        if self._bestValues == None:
            return None
        self._bestAmp = self._bestValues["amp"] 
        print(f"Proxy {self._name}, bestamp = {self._bestAmp}")
        return self._bestAmp
    
    @property
    def bestFreq(self):
        if self._bestValues == None:
            return None
        self._bestFreq = self._bestValues["freq"] 
        return self._bestValues["freq"]
    
    @property
    def bestPhase(self):
        if self._bestValues == None:
            return None
        self._bestPhase = self._bestValues["phase"]
        return self._bestValues["phase"]
    
    @property
    def bestOffset(self):
        if self._bestValues == None:
            return None
        self._bestOffset = self._bestValues["offset"]
        return self._bestValues["offset"]
    
    @property
    def WF(self):
        return self._WF
    
    @WF.setter
    def WF(self, newWF):
        self._WF = newWF

    @property
    def amp(self):
        return self._amp

    @amp.setter
    def amp(self, newVal):
        """Property for setting the amp parameter of the SineModel. This method also call the makeParam function of this class,
        in order to set the proper lmfit params for doing the fit."""
        self._amp = newVal
        #self.makeParam()
    
    @property
    def phase(self):
        return self._phase

    @phase.setter
    def phase(self, newVal):
        self._phase = newVal
        


    @property
    def offset(self):
        return self._offset 

    @offset.setter
    def offset(self, newVal):
        self._offset = newVal
        
    @property
    def freq(self):
        return self._freq

    @freq.setter
    def freq(self, newVal):
        self._freq = newVal
        
    @property
    def phaseDeg(self):
        return (self._phase*180.0)/math.pi
    
    @property     
    def xdat(self):
        self._xdat = self._WF.scaledXdata
        return self._xdat

    @property     
    def ydat(self):
        self._ydat = self._WF.scaledYdata
        return self._ydat    

    @property     
    def yfit(self):
        myamp = self._bestValues["amp"]
        myfreq = self._bestValues["freq"]
        myphase = self._bestValues["phase"]
        myoffset = self._bestValues["offset"]
        self._yfit = self.sine_function(x=self._xdat,amp=myamp, freq=myfreq, phase=myphase, offset=myoffset)
    
        return self._yfit

    def setData(self, xdata, ydata):
        self._xdat = xdata
        self._ydat = ydata

    def setAPrioriData(self, amp=0, freq=0, phase=0, offset = 0):
        """
        This method sets the first parameters quesses of sine function to be fitparameters.
        This method has to be called first in order to create the correct messages, which will be sent to the process when calling startFitting.
        """
        if self._debugPrint:
            print("Proxy sets a priori data")
        self._amp = amp
        self._freq = freq
        self._phase = phase
        self._offset = offset       

    def startFitting(self):
        """
        Method for combining the 'params' and 'data' dicts into one "message "dict, which will be added to  the inQueue of the associate process of this proxy class. The associate process will get the message dict from its  input queue (inQueue), after it will start the fitting process.        
        """
        fitData = FitProcessQueueData(self.amp, self.freq, self.phase, self.offset, self.xdat, self.ydat)
        if self._debugPrint:
            print("PhaseFittingProcessProxy: Sending FitProcessQueueData to process")
        self._inQueue.put([fitData])

    def makeParam(self):
        print("Not implemented. Use createParamsDict and send it to process by calling startFitting.")

    def endProcess(self):
        if self._debugPrint:
            print("Proxy puts STOP message for process in Queue.")
        self._inQueue.put("STOP")
    
    def getBestValues(self):
        if self._debugPrint:
            print("Proxy getting data from queue")
        bestValDict = self._outQueue.get()
        self._bestValues = bestValDict
        if self._debugPrint:
            print("got bestvaluels from queue, return now.")
        return bestValDict
class MPFitFactorizer(Process):
    """
    This multiprocessing.Process extension is a dedicated process for managing:
    
    1. The creation of queues for doing the necessary communication between all processes.
    2. The creation of all PhaseFitting workerprocesses 
    3. The creation of all PhaseFittingProxy objects for interfacing with all worker processes by putting items in and/or getting items off the queue.
    4. Because this class is a Process by extension, its run() method will live in side a process on a processor, which will, together with other methodes of this class must implements following functionality:
    
        a. Able to accept fitjobs from one client i.e. the labautomation script, without blocking.
        b. Do some booking which fitjobs are processed and which one aren't. E.g. use the frequency setted and if no result is added to it, then result for that fit is pending.
        c. Putting the accepted job as an item onto the processing queues.
        d. If a worker process has completed a fitjob, the results (bestvalues of the fit) must be taken from the result queue and added to the list of result.
        e. The client will signal this class when it likes to have the results of all jobs, which is the same as a kind of quit message.
        f. After receiving the collect for result message, this class waits until all jobs finished, collects all the results, puts them in a list and returns this list to the client. 
         
    """
    
    def run(self):
        """
        pseudo code:
        wacht op een resultaat in één van de resultQueues
        haal item uit betreffende Queue
        Plaats item op juiste plek in resultList
        Begin bovenaan, totdat "STOP"
        """
        pass
    pass        
