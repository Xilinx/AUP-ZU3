# Copyright (C) 2025 Advanced Micro Devices, Inc.
# SPDX-License-Identifier: BSD-3-Clause

import time

from pynq import DefaultHierarchy
from pynq.lib.iic import AxiIIC


class AudioAIC3104(DefaultHierarchy):
    I2C_ADDRESS = 0x18

    _SOFT_RESET = 1
    _PGA_L_GAIN = 15
    _PGA_R_GAIN = 16
    _MIC2L_R_TO_L_ADC = 17
    _MIC2_LINE2_TO_R_ADC = 18
    _LINE1L_TO_L_ADC = 19
    _LINE1R_TO_R_ADC = 22
    _PGA_L_TO_LEFT_LOP = 81
    _PGA_R_TO_RIGHT_LOP = 91
    _LEFT_LOP_LEVEL = 86
    _RIGHT_LOP_LEVEL = 93

    def __init__(self, description):
        super().__init__(description)
        self._iic = self.axi_iic_aic
        self._reset_pin = self.axi_gpio_0.channel1
        self._reset_pin.setdirection("out")
        self._reset_pin.setlength(1)
        self.reset()

    @staticmethod
    def checkhierarchy(description):
        ips = description.get("ip", {})
        return all(name in ips for name in (
            "axi_iic_aic", "axi_gpio_0",
            "i2s_receiver_0", "i2s_transmitter_0"))

    def write_reg(self, register, value):
        self._iic.send(self.I2C_ADDRESS, bytes([register, value]), 2)

    def read_reg(self, register):
        self._iic.send(self.I2C_ADDRESS, bytes([register]), 1,
                       AxiIIC.REPEAT_START)
        data = bytearray(1)
        self._iic.receive(self.I2C_ADDRESS,
                          AxiIIC._ffi.from_buffer(data), 1)
        return data[0]

    def reset(self):
        self._reset_pin.write(0, 1)
        time.sleep(0.1)
        self._reset_pin.write(1, 1)
        time.sleep(0.2)
        self.write_reg(0, 0)
        self.write_reg(self._SOFT_RESET, 0x80)
        time.sleep(0.1)

    def select_line_in(self):
        self.write_reg(self._LINE1L_TO_L_ADC, 0x04)
        self.write_reg(self._LINE1R_TO_R_ADC, 0x04)
        self.write_reg(self._MIC2L_R_TO_L_ADC, 0x00)
        self.write_reg(self._MIC2_LINE2_TO_R_ADC, 0x00)
        self.write_reg(self._PGA_L_GAIN, 0x00)
        self.write_reg(self._PGA_R_GAIN, 0x00)

    def bypass_start(self):
        self.write_reg(self._PGA_L_TO_LEFT_LOP, 0x80)
        self.write_reg(self._PGA_R_TO_RIGHT_LOP, 0x80)
        self.write_reg(self._LEFT_LOP_LEVEL, 0x09)
        self.write_reg(self._RIGHT_LOP_LEVEL, 0x09)

    def bypass_stop(self):
        self.write_reg(self._LEFT_LOP_LEVEL, 0x00)
        self.write_reg(self._RIGHT_LOP_LEVEL, 0x00)
        self.write_reg(self._PGA_L_TO_LEFT_LOP, 0x00)
        self.write_reg(self._PGA_R_TO_RIGHT_LOP, 0x00)

    def bypass(self, seconds):
        self.bypass_start()
        try:
            time.sleep(seconds)
        finally:
            self.bypass_stop()
