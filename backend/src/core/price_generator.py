"""
Price Generator - Modelos de geração de preços
Suporta diferentes modelos de dinâmica de preços
"""
import random
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, List
from enum import Enum

from .asset_config import AssetConfig, VolatilityConfig


class PriceModel(Enum):
    """Modelos de preço disponíveis"""
    RANDOM_WALK = "random_walk"
    GBM = "gbm"                     # Geometric Brownian Motion
    MEAN_REVERSION = "mean_reversion"  # Ornstein-Uhlenbeck
    JUMP_DIFFUSION = "jump_diffusion"  # Merton Jump Diffusion


@dataclass
class PriceState:
    """Estado atual do gerador de preços"""
    current_price: float
    volatility: float
    drift: float = 0.0
    last_return: float = 0.0


class BasePriceGenerator(ABC):
    """Classe base para geradores de preço"""
    
    def __init__(self, config: AssetConfig):
        self.config = config
        self.vol_config = config.volatility_config
        self.state = PriceState(
            current_price=config.initial_price,
            volatility=self.vol_config.base_volatility
        )
        self._price_history: List[float] = [config.initial_price]
    
    @abstractmethod
    def generate_next_price(self) -> float:
        """Gera o próximo preço"""
        pass
    
    @property
    def current_price(self) -> float:
        return self.state.current_price
    
    @property
    def price_history(self) -> List[float]:
        return self._price_history
    
    def update_volatility(self, new_vol: float):
        """Atualiza volatilidade dinamicamente"""
        self.state.volatility = new_vol
    
    def _apply_tick_size(self, price: float) -> float:
        """Arredonda para o tick size"""
        return self.config.round_price(price)


class RandomWalkGenerator(BasePriceGenerator):
    """Gerador simples de random walk"""
    
    def generate_next_price(self) -> float:
        vol = self.state.volatility
        price = self.state.current_price
        
        # Random walk com volatilidade
        change = random.gauss(0, vol * price)
        new_price = max(self.config.tick_size, price + change)
        
        new_price = self._apply_tick_size(new_price)
        self.state.current_price = new_price
        self.state.last_return = (new_price - price) / price if price > 0 else 0
        self._price_history.append(new_price)
        
        return new_price


class GBMGenerator(BasePriceGenerator):
    """
    Geometric Brownian Motion (Movimento Browniano Geométrico)
    dS = μSdt + σSdW
    """
    
    def __init__(self, config: AssetConfig, drift: float = 0.0, dt: float = 1/252):
        super().__init__(config)
        self.drift = drift  # μ (drift/tendência)
        self.dt = dt        # Passo de tempo (1/252 = 1 dia de trading)
    
    def generate_next_price(self) -> float:
        S = self.state.current_price
        mu = self.drift
        sigma = self.state.volatility
        dt = self.dt
        
        # GBM: S(t+dt) = S(t) * exp((μ - σ²/2)dt + σ√dt * Z)
        Z = random.gauss(0, 1)
        drift_term = (mu - 0.5 * sigma**2) * dt
        diffusion_term = sigma * math.sqrt(dt) * Z
        
        new_price = S * math.exp(drift_term + diffusion_term)
        new_price = max(self.config.tick_size, new_price)
        new_price = self._apply_tick_size(new_price)
        
        self.state.last_return = (new_price - S) / S
        self.state.current_price = new_price
        self._price_history.append(new_price)
        
        return new_price


class MeanReversionGenerator(BasePriceGenerator):
    """
    Mean Reversion (Ornstein-Uhlenbeck)
    dS = θ(μ - S)dt + σdW
    
    Preço tende a voltar para a média
    """
    
    def __init__(self, config: AssetConfig, mean_price: Optional[float] = None, 
                 reversion_speed: float = 0.1, dt: float = 1/252):
        super().__init__(config)
        self.mean_price = mean_price or config.initial_price
        self.theta = reversion_speed  # Velocidade de reversão
        self.dt = dt
    
    def generate_next_price(self) -> float:
        S = self.state.current_price
        mu = self.mean_price
        theta = self.theta
        sigma = self.state.volatility
        dt = self.dt
        
        # OU: dS = θ(μ - S)dt + σdW
        Z = random.gauss(0, 1)
        drift = theta * (mu - S) * dt
        diffusion = sigma * math.sqrt(dt) * Z
        
        new_price = S + drift + diffusion
        new_price = max(self.config.tick_size, new_price)
        new_price = self._apply_tick_size(new_price)
        
        self.state.last_return = (new_price - S) / S
        self.state.current_price = new_price
        self._price_history.append(new_price)
        
        return new_price


class JumpDiffusionGenerator(BasePriceGenerator):
    """
    Merton Jump Diffusion
    GBM + Poisson jumps (flash crashes, news events)
    """
    
    def __init__(self, config: AssetConfig, drift: float = 0.0, dt: float = 1/252):
        super().__init__(config)
        self.drift = drift
        self.dt = dt
        self.jump_prob = config.volatility_config.jump_probability
        self.jump_magnitude = config.volatility_config.jump_magnitude
    
    def generate_next_price(self) -> float:
        S = self.state.current_price
        mu = self.drift
        sigma = self.state.volatility
        dt = self.dt
        
        # GBM component
        Z = random.gauss(0, 1)
        drift_term = (mu - 0.5 * sigma**2) * dt
        diffusion_term = sigma * math.sqrt(dt) * Z
        
        # Jump component (Poisson)
        jump = 0.0
        if random.random() < self.jump_prob:
            # Jump pode ser positivo ou negativo
            jump_direction = 1 if random.random() > 0.5 else -1
            jump = jump_direction * random.uniform(0.5, 1.0) * self.jump_magnitude
        
        new_price = S * math.exp(drift_term + diffusion_term + jump)
        new_price = max(self.config.tick_size, new_price)
        new_price = self._apply_tick_size(new_price)
        
        self.state.last_return = (new_price - S) / S
        self.state.current_price = new_price
        self._price_history.append(new_price)
        
        return new_price


class PriceGeneratorFactory:
    """Factory para criar geradores de preço"""
    
    @staticmethod
    def create(model: PriceModel, config: AssetConfig, **kwargs) -> BasePriceGenerator:
        generators = {
            PriceModel.RANDOM_WALK: RandomWalkGenerator,
            PriceModel.GBM: GBMGenerator,
            PriceModel.MEAN_REVERSION: MeanReversionGenerator,
            PriceModel.JUMP_DIFFUSION: JumpDiffusionGenerator,
        }
        
        generator_class = generators.get(model)
        if generator_class is None:
            raise ValueError(f"Modelo não suportado: {model}")
        
        return generator_class(config, **kwargs)
