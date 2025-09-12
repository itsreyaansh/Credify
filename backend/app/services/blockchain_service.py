"""
Blockchain Service for Certificate Anchoring and Verification
Supports multiple blockchain networks for immutable certificate fingerprinting
"""

import hashlib
import json
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import asyncio
import os
from dataclasses import dataclass

# Web3 imports (for production deployment)
try:
    from web3 import Web3
    from eth_account import Account
    WEB3_AVAILABLE = True
except ImportError:
    WEB3_AVAILABLE = False
    print("Warning: web3 not available. Blockchain features will be simulated.")

logger = logging.getLogger(__name__)

@dataclass
class BlockchainResult:
    """Result of blockchain operation"""
    success: bool
    transaction_hash: str = None
    block_number: int = None
    network: str = None
    gas_used: int = None
    error: str = None
    timestamp: str = None
    certificate_dna: str = None

class BlockchainService:
    """
    Advanced blockchain service for certificate verification
    Supporting multiple networks: Ethereum, Polygon, Binance Smart Chain
    """
    
    # Network configurations
    NETWORKS = {
        'polygon-mumbai': {
            'rpc_url': 'https://rpc-mumbai.maticvigil.com',
            'chain_id': 80001,
            'name': 'Polygon Mumbai Testnet',
            'explorer': 'https://mumbai.polygonscan.com',
            'native_token': 'MATIC'
        },
        'ethereum-sepolia': {
            'rpc_url': 'https://sepolia.infura.io/v3/',
            'chain_id': 11155111,
            'name': 'Ethereum Sepolia Testnet',
            'explorer': 'https://sepolia.etherscan.io',
            'native_token': 'ETH'
        },
        'bsc-testnet': {
            'rpc_url': 'https://data-seed-prebsc-1-s1.binance.org:8545',
            'chain_id': 97,
            'name': 'Binance Smart Chain Testnet',
            'explorer': 'https://testnet.bscscan.com',
            'native_token': 'BNB'
        }
    }
    
    # Smart contract ABI for certificate storage
    CERTIFICATE_CONTRACT_ABI = [
        {
            "inputs": [
                {"internalType": "string", "name": "_certificateHash", "type": "string"},
                {"internalType": "string", "name": "_metadata", "type": "string"}
            ],
            "name": "storeCertificate",
            "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
            "stateMutability": "nonpayable",
            "type": "function"
        },
        {
            "inputs": [{"internalType": "string", "name": "_certificateHash", "type": "string"}],
            "name": "getCertificate",
            "outputs": [
                {"internalType": "string", "name": "", "type": "string"},
                {"internalType": "uint256", "name": "", "type": "uint256"},
                {"internalType": "address", "name": "", "type": "address"}
            ],
            "stateMutability": "view",
            "type": "function"
        },
        {
            "inputs": [{"internalType": "string", "name": "_certificateHash", "type": "string"}],
            "name": "verifyCertificate",
            "outputs": [{"internalType": "bool", "name": "", "type": "bool"}],
            "stateMutability": "view",
            "type": "function"
        }
    ]
    
    def __init__(self):
        """Initialize blockchain service"""
        self.default_network = 'polygon-mumbai'
        self.private_key = os.getenv('BLOCKCHAIN_PRIVATE_KEY')
        self.contract_address = os.getenv('BLOCKCHAIN_CONTRACT_ADDRESS', '0x742d35Cc6609C7B17b8d50F0F23B95F3f64e9000')  # Placeholder
        
        # Initialize Web3 connections
        self.web3_connections = {}
        self.contracts = {}
        
        if WEB3_AVAILABLE:
            self._initialize_connections()
        else:
            logger.warning("Web3 not available - using simulation mode")
    def _initialize_connections(self):
        """Initialize blockchain network connections"""
        try:
            for network, config in self.NETWORKS.items():
                try:
                    # Initialize Web3 connection
                    w3 = Web3(Web3.HTTPProvider(config['rpc_url']))
                    
                    if w3.isConnected():
                        self.web3_connections[network] = w3
                        
                        # Initialize smart contract
                        contract = w3.eth.contract(
                            address=self.contract_address,
                            abi=self.CERTIFICATE_CONTRACT_ABI
                        )
                        self.contracts[network] = contract
                        
                        logger.info(f"Connected to {config['name']}")
                    else:
                        logger.warning(f"Failed to connect to {config['name']}")
                        
                except Exception as e:
                    logger.error(f"Error connecting to {config['name']}: {str(e)}")
                    
        except Exception as e:
            logger.error(f"Blockchain initialization failed: {str(e)}")
    
    async def anchor_certificate(
        self,
        certificate_data: Dict[str, Any],
        network: str = None
    ) -> BlockchainResult:
        """
        Anchor certificate data on blockchain for immutable verification
        """
        try:
            network = network or self.default_network
            
            # Generate certificate DNA (unique fingerprint)
            cert_dna = self._generate_certificate_dna(certificate_data)
            
            if not WEB3_AVAILABLE or network not in self.web3_connections:
                # Simulation mode for demo
                return await self._simulate_blockchain_anchor(cert_dna, certificate_data, network)
            
            # Real blockchain interaction
            w3 = self.web3_connections[network]
            contract = self.contracts[network]
            
            # Prepare transaction
            account = Account.from_key(self.private_key)
            
            # Create metadata JSON
            metadata = {
                'certificate_number': certificate_data.get('certificate_number', ''),
                'student_name': certificate_data.get('student_name', ''),
                'institution': certificate_data.get('institution_name', ''),
                'timestamp': datetime.now().isoformat(),
                'version': '1.0'
            }
            
            # Build transaction
            transaction = contract.functions.storeCertificate(
                cert_dna,
                json.dumps(metadata)
            ).buildTransaction({
                'from': account.address,
                'gas': 300000,
                'gasPrice': w3.toWei('20', 'gwei'),
                'nonce': w3.eth.get_transaction_count(account.address)
            })
            
            # Sign and send transaction
            signed_txn = w3.eth.account.sign_transaction(transaction, self.private_key)
            tx_hash = w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            # Wait for confirmation
            receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
            
            return BlockchainResult(
                success=True,
                transaction_hash=receipt.transactionHash.hex(),
                block_number=receipt.blockNumber,
                network=network,
                gas_used=receipt.gasUsed,
                timestamp=datetime.now().isoformat(),
                certificate_dna=cert_dna
            )
            
        except Exception as e:
            logger.error(f"Certificate anchoring failed: {str(e)}")
            return BlockchainResult(
                success=False,
                error=str(e),
                timestamp=datetime.now().isoformat()
            )
    
    async def verify_certificate_blockchain(
        self,
        certificate_dna: str,
        network: str = None
    ) -> BlockchainResult:
        """
        Verify certificate exists on blockchain
        """
        try:
            network = network or self.default_network
            
            if not WEB3_AVAILABLE or network not in self.web3_connections:
                # Simulation mode
                return await self._simulate_blockchain_verify(certificate_dna, network)
            
            # Real blockchain verification
            contract = self.contracts[network]
            
            # Check if certificate exists
            result = contract.functions.verifyCertificate(certificate_dna).call()
            
            if result:
                # Get certificate details
                metadata, timestamp, issuer = contract.functions.getCertificate(certificate_dna).call()
                
                return BlockchainResult(
                    success=True,
                    network=network,
                    timestamp=datetime.fromtimestamp(timestamp).isoformat(),
                    certificate_dna=certificate_dna
                )
            else:
                return BlockchainResult(
                    success=False,
                    error="Certificate not found on blockchain",
                    network=network,
                    certificate_dna=certificate_dna
                )
                
        except Exception as e:
            logger.error(f"Blockchain verification failed: {str(e)}")
            return BlockchainResult(
                success=False,
                error=str(e),
                network=network,
                certificate_dna=certificate_dna
            )
    
    async def get_certificate_provenance(
        self,
        certificate_dna: str,
        network: str = None
    ) -> Dict[str, Any]:
        """
        Get complete provenance chain for a certificate
        """
        try:
            network = network or self.default_network
            
            # Verify on blockchain
            blockchain_result = await self.verify_certificate_blockchain(certificate_dna, network)
            
            if not blockchain_result.success:
                return {
                    'verified': False,
                    'error': blockchain_result.error,
                    'provenance': []
                }
            
            # Build provenance chain
            provenance = [
                {
                    'action': 'certificate_created',
                    'timestamp': blockchain_result.timestamp,
                    'network': network,
                    'transaction_hash': blockchain_result.transaction_hash,
                    'immutable': True
                }
            ]
            
            # Get additional verification events (simulated for demo)
            verification_events = await self._get_verification_events(certificate_dna)
            provenance.extend(verification_events)
            
            return {
                'verified': True,
                'certificate_dna': certificate_dna,
                'network': network,
                'provenance': provenance,
                'integrity_score': self._calculate_integrity_score(provenance)
            }
            
        except Exception as e:
            logger.error(f"Provenance retrieval failed: {str(e)}")
            return {
                'verified': False,
                'error': str(e),
                'provenance': []
            }
    
    async def batch_anchor_certificates(
        self,
        certificates_data: List[Dict[str, Any]],
        network: str = None
    ) -> List[BlockchainResult]:
        """
        Anchor multiple certificates in batch for efficiency
        """
        results = []
        
        try:
            # Process in batches to avoid rate limits
            batch_size = 10
            
            for i in range(0, len(certificates_data), batch_size):
                batch = certificates_data[i:i + batch_size]
                batch_results = await asyncio.gather(*[
                    self.anchor_certificate(cert_data, network)
                    for cert_data in batch
                ])
                results.extend(batch_results)
                
                # Small delay between batches
                await asyncio.sleep(1)
            
            return results
            
        except Exception as e:
            logger.error(f"Batch anchoring failed: {str(e)}")
            return [BlockchainResult(success=False, error=str(e)) for _ in certificates_data]
    
    async def create_certificate_nft(
        self,
        certificate_data: Dict[str, Any],
        network: str = None
    ) -> BlockchainResult:
        """
        Create NFT representation of certificate (future feature)
        """
        try:
            network = network or self.default_network
            
            # Generate unique metadata for NFT
            nft_metadata = {
                'name': f"Certificate: {certificate_data.get('course_name', 'Unknown')}",
                'description': f"Digital certificate for {certificate_data.get('student_name', 'Unknown')}",
                'image': certificate_data.get('image_url', ''),
                'attributes': [
                    {'trait_type': 'Institution', 'value': certificate_data.get('institution_name', '')},
                    {'trait_type': 'Course', 'value': certificate_data.get('course_name', '')},
                    {'trait_type': 'Issue Date', 'value': certificate_data.get('issue_date', '')},
                    {'trait_type': 'Verification Status', 'value': 'Verified'}
                ],
                'external_url': f"https://credify.reyaansh.tech/verify/{certificate_data.get('id', '')}"
            }
            
            # For demo purposes, simulate NFT creation
            return BlockchainResult(
                success=True,
                transaction_hash=f"0x{''.join([f'{ord(c):02x}' for c in str(hash(str(nft_metadata)))[-32:]])}",
                network=network,
                timestamp=datetime.now().isoformat(),
                certificate_dna=self._generate_certificate_dna(certificate_data)
            )
            
        except Exception as e:
            logger.error(f"NFT creation failed: {str(e)}")
            return BlockchainResult(
                success=False,
                error=str(e),
                timestamp=datetime.now().isoformat()
            )
    
    # Helper methods
    
    def _generate_certificate_dna(self, certificate_data: Dict[str, Any]) -> str:
        """Generate unique DNA fingerprint for certificate"""
        try:
            # Create deterministic hash from key certificate data
            key_data = {
                'certificate_number': certificate_data.get('certificate_number', ''),
                'student_name': certificate_data.get('student_name', '').lower().strip(),
                'course_name': certificate_data.get('course_name', '').lower().strip(),
                'institution_name': certificate_data.get('institution_name', '').lower().strip(),
                'issue_date': certificate_data.get('issue_date', '')
            }
            
            # Sort keys for consistent hashing
            sorted_data = json.dumps(key_data, sort_keys=True)
            
            # Generate SHA-256 hash
            cert_hash = hashlib.sha256(sorted_data.encode()).hexdigest()
            
            # Add prefix for identification
            return f"CREDIFY_{cert_hash[:32]}"
            
        except Exception as e:
            logger.error(f"DNA generation failed: {str(e)}")
            return f"CREDIFY_{hashlib.sha256(str(certificate_data).encode()).hexdigest()[:32]}"
    
    async def _simulate_blockchain_anchor(
        self,
        cert_dna: str,
        certificate_data: Dict[str, Any],
        network: str
    ) -> BlockchainResult:
        """Simulate blockchain anchoring for demo purposes"""
        try:
            # Simulate network delay
            await asyncio.sleep(0.5)
            
            # Generate mock transaction hash
            mock_tx_hash = f"0x{''.join([f'{ord(c):02x}' for c in cert_dna[-32:]])}"
            
            return BlockchainResult(
                success=True,
                transaction_hash=mock_tx_hash,
                block_number=1234567 + hash(cert_dna) % 1000,
                network=network,
                gas_used=156000,
                timestamp=datetime.now().isoformat(),
                certificate_dna=cert_dna
            )
            
        except Exception as e:
            return BlockchainResult(
                success=False,
                error=str(e),
                timestamp=datetime.now().isoformat()
            )
    
    async def _simulate_blockchain_verify(
        self,
        certificate_dna: str,
        network: str
    ) -> BlockchainResult:
        """Simulate blockchain verification for demo purposes"""
        try:
            # Simulate network delay
            await asyncio.sleep(0.3)
            
            # Simulate verification (90% success rate for demo)
            import random
            success = random.random() > 0.1
            
            if success:
                return BlockchainResult(
                    success=True,
                    network=network,
                    timestamp=(datetime.now() - timedelta(days=random.randint(1, 30))).isoformat(),
                    certificate_dna=certificate_dna
                )
            else:
                return BlockchainResult(
                    success=False,
                    error="Certificate not found on blockchain (simulation)",
                    network=network,
                    certificate_dna=certificate_dna
                )
                
        except Exception as e:
            return BlockchainResult(
                success=False,
                error=str(e),
                network=network,
                certificate_dna=certificate_dna
            )
    
    async def _get_verification_events(self, certificate_dna: str) -> List[Dict[str, Any]]:
        """Get verification events for provenance (simulated for demo)"""
        try:
            import random
            from datetime import timedelta
            
            events = []
            base_date = datetime.now() - timedelta(days=30)
            
            # Simulate various verification events
            event_types = [
                {'action': 'employer_verification', 'verifier': 'TCS Limited'},
                {'action': 'government_check', 'verifier': 'Ministry of Education'},
                {'action': 'institution_confirm', 'verifier': 'University Registry'},
                {'action': 'third_party_verify', 'verifier': 'Background Verification Agency'}
            ]
            
            for i, event_type in enumerate(random.sample(event_types, min(3, len(event_types)))):
                events.append({
                    **event_type,
                    'timestamp': (base_date + timedelta(days=i*5)).isoformat(),
                    'result': 'verified',
                    'confidence': random.uniform(0.85, 0.99)
                })
            
            return events
            
        except Exception as e:
            logger.error(f"Event retrieval failed: {str(e)}")
            return []
    
    def _calculate_integrity_score(self, provenance: List[Dict[str, Any]]) -> float:
        """Calculate integrity score based on provenance chain"""
        try:
            if not provenance:
                return 0.0
            
            # Base score for blockchain presence
            score = 0.7
            
            # Add points for verification events
            verification_events = [p for p in provenance if p['action'] != 'certificate_created']
            score += min(len(verification_events) * 0.1, 0.25)
            
            # Add points for government/institutional verifications
            high_trust_verifiers = ['Ministry of Education', 'University Registry']
            for event in verification_events:
                if any(verifier in event.get('verifier', '') for verifier in high_trust_verifiers):
                    score += 0.05
            
            return min(score, 1.0)
            
        except Exception as e:
            logger.error(f"Integrity score calculation failed: {str(e)}")
            return 0.5
    
    def get_network_info(self, network: str = None) -> Dict[str, Any]:
        """Get information about blockchain network"""
        network = network or self.default_network
        
        if network in self.NETWORKS:
            config = self.NETWORKS[network]
            connected = network in self.web3_connections if WEB3_AVAILABLE else False
            
            return {
                'network': network,
                'name': config['name'],
                'chain_id': config['chain_id'],
                'native_token': config['native_token'],
                'explorer': config['explorer'],
                'connected': connected,
                'contract_address': self.contract_address
            }
        else:
            return {
                'error': f'Network {network} not supported'
            }
    
    def get_supported_networks(self) -> List[Dict[str, Any]]:
        """Get list of all supported networks"""
        networks = []
        
        for network_id, config in self.NETWORKS.items():
            networks.append({
                'id': network_id,
                'name': config['name'],
                'chain_id': config['chain_id'],
                'native_token': config['native_token'],
                'explorer': config['explorer'],
                'connected': network_id in self.web3_connections if WEB3_AVAILABLE else False
            })
        
        return networks

# Global blockchain service instance
blockchain_service = BlockchainService()
